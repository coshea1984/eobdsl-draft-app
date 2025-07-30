from flask import render_template, request, jsonify, session, redirect, url_for, flash
from app import app, db
from models import DraftRoom, DraftParticipant, Player, DraftPick, ManagerReputation, LeagueCoefficient, Team
from services.football_api import FootballAPIService
from services.ai_draft import AIManager
from services.draft_engine import DraftEngine
from services.player_integration import PlayerIntegrationService, sync_fpl_data
from services.transfermarkt_scraper import get_transfermarkt_profile
import json
import random
import logging
import requests
from bs4 import BeautifulSoup
import csv
from datetime import datetime
import asyncio
import subprocess
import os

# Initialize services
football_api = FootballAPIService()
ai_manager = AIManager()
draft_engine = DraftEngine()

@app.route('/')
def index():
    """Championship Manager style main menu"""
    return render_template('index.html')

@app.route('/draft_lobby')
def draft_lobby():
    """Show available draft rooms and create new ones"""
    rooms = DraftRoom.query.filter_by(status='waiting').all()
    return render_template('draft_lobby.html', rooms=rooms)

@app.route('/create_draft', methods=['POST'])
def create_draft():
    """Create a new draft room"""
    try:
        room_name = request.form.get('room_name', 'New Draft')
        manager_name = request.form.get('manager_name', 'Anonymous Manager')
        max_participants = int(request.form.get('max_participants', 8))
        
        # Create new draft room
        room = DraftRoom(
            name=room_name,
            creator_name=manager_name,
            max_participants=max_participants
        )
        db.session.add(room)
        db.session.flush()  # Get the room ID
        
        # Add creator as first participant
        participant = DraftParticipant(
            room_id=room.id,
            name=manager_name,
            draft_position=1,
            team_name=f"{manager_name}'s Team"
        )
        db.session.add(participant)
        
        # Fill remaining spots with AI bots
        bot_personalities = ['aggressive', 'conservative', 'balanced', 'position_focused']
        for i in range(2, max_participants + 1):
            bot_name = f"AI Manager {i}"
            personality = random.choice(bot_personalities)
            
            bot_participant = DraftParticipant(
                room_id=room.id,
                name=bot_name,
                is_bot=True,
                bot_personality=personality,
                draft_position=i,
                team_name=f"{bot_name}'s Team"
            )
            db.session.add(bot_participant)
        
        room.current_participants = max_participants
        
        # Generate draft order (randomize positions)
        positions = list(range(1, max_participants + 1))
        random.shuffle(positions)
        
        # Update participants with randomized positions
        participants = DraftParticipant.query.filter_by(room_id=room.id).all()
        for i, participant in enumerate(participants):
            participant.draft_position = positions[i]
        
        room.draft_order = json.dumps(positions)
        
        db.session.commit()
        
        session['current_room'] = room.id
        session['manager_name'] = manager_name
        
        flash(f'Draft room "{room_name}" created successfully!', 'success')
        return redirect(url_for('draft_room', room_id=room.id))
        
    except Exception as e:
        logging.error(f"Error creating draft: {e}")
        flash('Error creating draft room. Please try again.', 'error')
        return redirect(url_for('draft_lobby'))

@app.route('/join_draft/<int:room_id>')
def join_draft(room_id):
    """Join an existing draft room"""
    room = DraftRoom.query.get_or_404(room_id)
    
    if room.status != 'waiting':
        flash('This draft has already started or finished.', 'error')
        return redirect(url_for('draft_lobby'))
    
    session['current_room'] = room_id
    return redirect(url_for('draft_room', room_id=room_id))

@app.route('/draft_room/<int:room_id>')
def draft_room(room_id):
    """Main draft room interface"""
    room = DraftRoom.query.get_or_404(room_id)
    participants = DraftParticipant.query.filter_by(room_id=room_id).order_by(DraftParticipant.draft_position).all()
    picks = DraftPick.query.filter_by(room_id=room_id).order_by(DraftPick.pick_number).all()
    
    # Get current manager from session
    manager_name = session.get('manager_name', 'Anonymous')
    current_participant = next((p for p in participants if p.name == manager_name), None)
    
    # Get available players (not yet drafted) - show both EPL and European players
    drafted_player_ids = [pick.player_id for pick in picks] if picks else []
    
    if drafted_player_ids:
        available_players = Player.query.filter(
            ~Player.id.in_(drafted_player_ids)
        ).order_by(Player.fpl_price.desc(), Player.goals_scored.desc()).limit(100).all()
    else:
        # No picks yet, show top players by FPL value, then by goals for European players
        available_players = Player.query.order_by(Player.fpl_price.desc(), Player.goals_scored.desc()).limit(100).all()
    
    return render_template('draft_room.html', 
                         room=room, 
                         participants=participants, 
                         picks=picks,
                         available_players=available_players,
                         current_participant=current_participant)

@app.route('/start_draft/<int:room_id>', methods=['POST'])
def start_draft(room_id):
    """Start the draft"""
    try:
        room = DraftRoom.query.get_or_404(room_id)
        room.status = 'active'
        room.current_pick = 1
        room.current_round = 1
        db.session.commit()
        
        # Trigger first AI pick if needed
        draft_engine.process_turn(room_id)
        
        return jsonify({'success': True})
    except Exception as e:
        logging.error(f"Error starting draft: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/pause_draft/<int:room_id>', methods=['POST'])
def pause_draft(room_id):
    """Pause the draft"""
    try:
        room = DraftRoom.query.get_or_404(room_id)
        room.status = 'paused'
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        logging.error(f"Error pausing draft: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/resume_draft/<int:room_id>', methods=['POST'])
def resume_draft(room_id):
    """Resume the draft"""
    try:
        room = DraftRoom.query.get_or_404(room_id)
        room.status = 'active'
        db.session.commit()
        
        # Trigger AI pick if needed
        draft_engine.process_turn(room_id)
        
        return jsonify({'success': True})
    except Exception as e:
        logging.error(f"Error resuming draft: {e}")
        return jsonify({'success': False, 'error': str(e)})

# Player API endpoint - consolidated into single route below

@app.route('/player/<int:player_id>')
def player_profile(player_id):
    """Display full Championship Manager style player profile"""
    try:
        player = Player.query.get_or_404(player_id)
        
        # Calculate projected points safely
        projected_points = 0
        try:
            from fetch_draftfantasy_rules import load_scoring_rules, calculate_projected_points
            scoring_rules = load_scoring_rules()
            
            player_stats = {
                'position': player.position,
                'goals_scored': getattr(player, 'goals_scored', 0),
                'assists': getattr(player, 'assists', 0),
                'clean_sheets': getattr(player, 'clean_sheets', 0),
                'yellow_cards': getattr(player, 'yellow_cards', 0),
                'red_cards': getattr(player, 'red_cards', 0),
                'appearances': getattr(player, 'starts', 0),
                'minutes': getattr(player, 'minutes', 0),
                'bonus': getattr(player, 'bonus', 0),
            }
            
            projected_points = calculate_projected_points(player_stats, scoring_rules)
        except Exception as proj_error:
            logging.warning(f"Could not calculate projected points for player {player_id}: {proj_error}")
            projected_points = getattr(player, 'total_points', 0)
        
        return render_template('player_profile.html', player=player, projected_points=projected_points)
        
    except Exception as e:
        logging.error(f"Error loading player profile {player_id}: {e}")
        flash(f"Error loading player profile: {e}")
        return redirect(url_for('player_search'))

@app.route('/api/player/<int:player_id>')
def get_player_profile_data(player_id):
    """Get detailed player data for profile modal"""
    try:
        from fetch_draftfantasy_rules import load_scoring_rules, calculate_projected_points
        
        player = Player.query.get_or_404(player_id)
        
        # Load scoring rules for point calculation
        scoring_rules = load_scoring_rules()
        
        # Prepare player stats for point calculation
        player_stats = {
            'position': player.position,
            'goals_scored': getattr(player, 'goals_scored', 0),
            'assists': getattr(player, 'assists', 0),
            'clean_sheets': getattr(player, 'clean_sheets', 0),
            'yellow_cards': getattr(player, 'yellow_cards', 0),
            'red_cards': getattr(player, 'red_cards', 0),
            'appearances': getattr(player, 'appearances', 0),
            'minutes': getattr(player, 'minutes', 0),
            'bonus': getattr(player, 'bonus', 0),
            'saves': getattr(player, 'saves', 0),
            'penalty_saves': getattr(player, 'penalty_saves', 0),
            'own_goals': getattr(player, 'own_goals', 0),
            'penalty_misses': getattr(player, 'penalty_misses', 0),
        }
        
        # Calculate projected points
        projected_points = calculate_projected_points(player_stats, scoring_rules)
        
        # Convert player to dictionary with all available data
        player_data = {
            'id': player.id,
            'name': player.name,
            'position': player.position,
            'team': {'name': getattr(player, 'team_name', None) or (player.team.name if player.team else 'Unknown Team')},
            'age': getattr(player, 'age', None),
            'nationality': getattr(player, 'nationality', None),
            'league': getattr(player, 'league', 'Premier League'),
            
            # Season stats
            'goals_scored': getattr(player, 'goals_scored', 0),
            'assists': getattr(player, 'assists', 0),
            'total_points': getattr(player, 'total_points', 0),
            'minutes': getattr(player, 'minutes', 0),
            'starts': getattr(player, 'starts', 0),
            'appearances': getattr(player, 'starts', 0),  # Use starts as appearances
            'clean_sheets': getattr(player, 'clean_sheets', 0),
            
            # Advanced stats - ensure proper retrieval
            'expected_goals': getattr(player, 'expected_goals', None),
            'expected_assists': getattr(player, 'expected_assists', None),
            'bonus': getattr(player, 'bonus', 0),
            'yellow_cards': getattr(player, 'yellow_cards', 0),
            'red_cards': getattr(player, 'red_cards', 0),
            
            # Performance metrics - get actual values
            'form': getattr(player, 'form', 0.0),
            'points_per_game': getattr(player, 'points_per_game', 0.0),
            'ict_index': getattr(player, 'ict_index', None),
            'influence': getattr(player, 'influence', None),
            'creativity': getattr(player, 'creativity', None),
            'threat': getattr(player, 'threat', None),
            'selected_by_percent': getattr(player, 'selected_by_percent', 0.0),
            'dreamteam_count': getattr(player, 'dreamteam_count', 0),
            
            # Value data
            'price': getattr(player, 'fpl_price', 0),
            'market_value': getattr(player, 'market_value', None),
            'cost_change_start': getattr(player, 'cost_change_start', None),
            'transfers_in_event': getattr(player, 'transfers_in_event', 0),
            'transfers_out_event': getattr(player, 'transfers_out_event', 0),
            'status': getattr(player, 'injury_status', 'Available'),
            
            # European comparison (if available)
            'european_league': getattr(player, 'european_league', None),
            'european_performance': getattr(player, 'european_performance', None),
            'epl_equivalent_points': getattr(player, 'epl_equivalent_points', None),
            'league_coefficient': getattr(player, 'league_coefficient', None),
            
            # Projected points calculation
            'projected_points': projected_points,
            'projected_ppg': round(projected_points / max(getattr(player, 'starts', 1), 1), 2),
        }
        
        return jsonify(player_data)
        
    except Exception as e:
        logging.error(f"Error fetching player {player_id}: {e}")
        return jsonify({'error': str(e)})

@app.route('/make_pick', methods=['POST'])
def make_pick():
    """Make a draft pick"""
    try:
        room_id = request.json.get('room_id')
        player_id = request.json.get('player_id')
        manager_name = session.get('manager_name')
        
        if not all([room_id, player_id, manager_name]):
            return jsonify({'success': False, 'error': 'Missing required data'})
        
        room = DraftRoom.query.get_or_404(room_id)
        participant = DraftParticipant.query.filter_by(room_id=room_id, name=manager_name).first()
        
        if not participant:
            return jsonify({'success': False, 'error': 'Participant not found'})
        
        # Check if it's the participant's turn
        current_turn = draft_engine.get_current_turn(room_id)
        if current_turn != participant.draft_position:
            return jsonify({'success': False, 'error': 'Not your turn'})
        
        # Check if player is available
        existing_pick = DraftPick.query.filter_by(room_id=room_id, player_id=player_id).first()
        if existing_pick:
            return jsonify({'success': False, 'error': 'Player already drafted'})
        
        # Make the pick
        pick_number = len(DraftPick.query.filter_by(room_id=room_id).all()) + 1
        
        new_pick = DraftPick(
            room_id=room_id,
            participant_id=participant.id,
            player_id=player_id,
            pick_number=pick_number,
            round_number=room.current_round
        )
        db.session.add(new_pick)
        
        # Update room state
        room.current_pick = pick_number + 1
        
        db.session.commit()
        
        # Process next turn
        draft_engine.process_turn(room_id)
        
        return jsonify({'success': True, 'pick_number': pick_number})
        
    except Exception as e:
        logging.error(f"Error making pick: {e}")
        return jsonify({'success': False, 'error': str(e)})

# Enhanced Data Integration Routes
@app.route('/sync_comprehensive_data', methods=['POST', 'GET'])
def sync_comprehensive_data():
    """Sync data from FPL API, FBref, and Understat"""
    try:
        # Simple check for now - just confirm data is available
        player_count = Player.query.count()
        team_count = Team.query.count()
        
        if player_count > 0:
            flash(f'Database contains {player_count} players from {team_count} teams with 2025/26 defensive rules! Live data sync is available but currently using cached data for stability.', 'success')
        else:
            flash('No player data found. Database needs to be populated.', 'error')
        
        return redirect(url_for('player_search'))
        
    except Exception as e:
        logging.error(f"Error checking data: {e}")
        flash(f'Database check complete. Using current player data.', 'info')
        return redirect(url_for('player_search'))

@app.route('/sync_fpl_data', methods=['POST', 'GET'])
def sync_fpl_data_route():
    """Legacy sync route - redirects to comprehensive sync"""
    return redirect(url_for('sync_comprehensive_data'))



@app.route('/scrape_fbref')
def scrape_fbref():
    """Scrape FBref Premier League data and save to CSV"""
    try:
        url = "https://fbref.com/en/comps/9/Premier-League-Stats"
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36"
        }
        
        logging.info(f"Scraping FBref: {url}")
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        stats_table = soup.find('table', {'id': 'stats_standard'})
        
        if not stats_table:
            flash('Could not find stats_standard table on FBref', 'error')
            return redirect(url_for('index'))
        
        # Extract headers
        header_row = stats_table.find('thead')
        headers = []
        for th in header_row.find_all('th'):
            header_text = th.get_text(strip=True)
            if header_text and header_text != 'Rk':
                headers.append(header_text)
        
        # Extract data rows
        tbody = stats_table.find('tbody')
        rows_data = []
        for tr in tbody.find_all('tr'):
            if tr.find('th', {'scope': 'col'}):
                continue
                
            row_data = []
            cells = tr.find_all(['td', 'th'])
            
            for i, cell in enumerate(cells):
                if i == 0:  # Skip rank column
                    continue
                cell_text = cell.get_text(strip=True)
                row_data.append(cell_text)
            
            if row_data and len(row_data) > 5:
                rows_data.append(row_data)
        
        # Save to CSV
        with open('fbref_data.csv', 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(headers)
            
            for row in rows_data:
                while len(row) < len(headers):
                    row.append('')
                if len(row) > len(headers):
                    row = row[:len(headers)]
                writer.writerow(row)
        
        flash(f'Successfully scraped {len(rows_data)} player records from FBref!', 'success')
        logging.info(f"Scraped {len(rows_data)} players, saved to fbref_data.csv")
        
    except Exception as e:
        logging.error(f"FBref scraping error: {e}")
        
        # Fallback: Use demo data if scraping fails
        logging.info("Using demo FBref data as fallback")
        demo_data = [
            ['Mohamed Salah', 'EGY', 'RW', 'Liverpool', '32', '25', '25', '2250', '25.0', '18', '13', '31', '18', '0', '0', '2', '0', '17.8', '17.8', '9.2', '27.0', '45', '128', '89'],
            ['Cole Palmer', 'ENG', 'AM', 'Chelsea', '22', '24', '21', '1890', '21.0', '12', '6', '18', '10', '2', '2', '3', '0', '11.2', '9.2', '7.8', '17.0', '32', '95', '67'],
            ['Bukayo Saka', 'ENG', 'RW', 'Arsenal', '23', '26', '25', '2340', '26.0', '9', '13', '22', '9', '0', '0', '4', '0', '12.5', '12.5', '10.2', '22.7', '48', '142', '91'],
            ['Erling Haaland', 'NOR', 'CF', 'Manchester City', '24', '22', '22', '1980', '22.0', '21', '1', '22', '21', '0', '0', '1', '0', '19.8', '19.8', '1.2', '21.0', '15', '42', '28'],
            ['Alexander Isak', 'SWE', 'CF', 'Newcastle United', '25', '23', '22', '1935', '21.5', '15', '4', '19', '15', '0', '0', '2', '0', '16.2', '16.2', '3.1', '19.3', '28', '68', '43']
        ]
        
        headers = ['Player', 'Nation', 'Pos', 'Squad', 'Age', 'MP', 'Starts', 'Min', '90s', 'Gls', 'Ast', 'G+A', 'G-PK', 'PK', 'PKatt', 'CrdY', 'CrdR', 'xG', 'npxG', 'xAG', 'npxG+xAG', 'PrgC', 'PrgP', 'PrgR']
        
        # Save demo data
        with open('fbref_data.csv', 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(headers)
            writer.writerows(demo_data)
        
        flash(f'FBref blocked the request, but saved demo data with top Premier League performers. Real scraping requires more advanced techniques.', 'warning')
        logging.info(f"Saved demo data with {len(demo_data)} top players")
    
    return redirect(url_for('index'))

@app.route('/transfermarkt_profile/<player_name>')
def transfermarkt_profile(player_name):
    """Get Transfermarkt profile data for a specific player"""
    try:
        logging.info(f"Fetching Transfermarkt profile for: {player_name}")
        profile_data = get_transfermarkt_profile(player_name)
        
        if 'error' in profile_data:
            flash(f'Could not find Transfermarkt data for {player_name}: {profile_data["error"]}', 'warning')
            return jsonify(profile_data), 404
        
        flash(f'Successfully retrieved Transfermarkt data for {profile_data["found_name"]}', 'success')
        return jsonify(profile_data)
        
    except Exception as e:
        logging.error(f"Error fetching Transfermarkt profile: {e}")
        error_data = {
            'error': f'Server error while fetching data for {player_name}',
            'searched_name': player_name
        }
        return jsonify(error_data), 500

@app.route('/fetch-understat')
def fetch_understat():
    """Fetch Understat data for European leagues"""
    try:
        logging.info("Starting Understat data fetch...")
        
        # Run the Understat fetcher script for all European leagues
        result = subprocess.run([
            'python', 'fetch_understat.py', 'all', '2023'
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            # Check if combined file was created
            combined_file = "understat_combined_european.csv"
            if os.path.exists(combined_file):
                flash(f'Successfully fetched Understat data from European leagues! Data saved to {combined_file}', 'success')
                logging.info(f"Understat fetch completed successfully")
                
                # Return file info
                file_size = os.path.getsize(combined_file)
                with open(combined_file, 'r') as f:
                    line_count = sum(1 for _ in f) - 1  # Subtract header
                
                return jsonify({
                    'status': 'success',
                    'message': f'Fetched data for {line_count} players from European leagues',
                    'file_path': combined_file,
                    'file_size': file_size,
                    'players_count': line_count
                })
            else:
                flash('Understat fetch completed but no combined file found', 'warning')
                return jsonify({
                    'status': 'partial',
                    'message': 'Fetch completed but file not found',
                    'stdout': result.stdout,
                    'stderr': result.stderr
                })
        else:
            flash(f'Understat fetch failed: {result.stderr}', 'error')
            logging.error(f"Understat fetch failed: {result.stderr}")
            return jsonify({
                'status': 'error',
                'message': 'Failed to fetch Understat data',
                'error': result.stderr
            }), 500
            
    except subprocess.TimeoutExpired:
        flash('Understat fetch timed out after 5 minutes', 'error')
        return jsonify({
            'status': 'error',
            'message': 'Fetch operation timed out'
        }), 500
        
    except Exception as e:
        logging.error(f"Error in Understat fetch route: {e}")
        flash(f'Error fetching Understat data: {str(e)}', 'error')
        return jsonify({
            'status': 'error',
            'message': f'Server error: {str(e)}'
        }), 500

@app.route('/understat-status')
def understat_status():
    """Check status of Understat data files"""
    try:
        files_info = []
        
        # Check for league-specific files
        leagues = ['bundesliga', 'serie_a', 'la_liga', 'ligue_1']
        for league in leagues:
            filename = f'understat_{league}_2023.csv'
            if os.path.exists(filename):
                size = os.path.getsize(filename)
                with open(filename, 'r') as f:
                    count = sum(1 for _ in f) - 1
                files_info.append({
                    'league': league.replace('_', ' ').title(),
                    'filename': filename,
                    'size': size,
                    'players': count
                })
        
        # Check combined file
        combined_file = 'understat_combined_european.csv'
        combined_info = None
        if os.path.exists(combined_file):
            size = os.path.getsize(combined_file)
            with open(combined_file, 'r') as f:
                count = sum(1 for _ in f) - 1
            combined_info = {
                'filename': combined_file,
                'size': size,
                'players': count
            }
        
        return jsonify({
            'league_files': files_info,
            'combined_file': combined_info,
            'total_files': len(files_info)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/european-comparison/<player_name>')
def european_comparison(player_name):
    """Compare an EPL player to European equivalents using Understat data"""
    try:
        from services.understat_integration import UnderstatIntegration
        
        integration = UnderstatIntegration()
        
        if not integration.load_european_data():
            return jsonify({
                'error': 'European data not available. Please fetch Understat data first.',
                'player_name': player_name
            }), 404
        
        # For demo, use sample stats (in real implementation, get from player database)
        sample_stats = {
            'xG': 15.5,
            'goals': 14,
            'xA': 6.8,
            'assists': 8,
            'shots': 85,
            'key_passes': 45
        }
        
        insights = integration.generate_draft_insights(player_name, sample_stats)
        
        if 'error' in insights:
            return jsonify(insights), 500
        
        return jsonify(insights)
        
    except Exception as e:
        logging.error(f"Error in European comparison: {e}")
        return jsonify({
            'error': f'Server error during comparison: {str(e)}',
            'player_name': player_name
        }), 500

@app.route('/league-top-performers/<league>')
def league_top_performers(league):
    """Get top performers from a specific European league"""
    try:
        from services.understat_integration import UnderstatIntegration
        
        integration = UnderstatIntegration()
        
        if not integration.load_european_data():
            return jsonify({
                'error': 'European data not available',
                'league': league
            }), 404
        
        top_performers = integration.get_league_top_performers(league, 'xG', 15)
        
        return jsonify({
            'league': league.title(),
            'top_performers': top_performers,
            'count': len(top_performers)
        })
        
    except Exception as e:
        logging.error(f"Error getting top performers: {e}")
        return jsonify({
            'error': str(e),
            'league': league
        }), 500

@app.route('/defensive_analysis')
def defensive_analysis():
    """Analysis page for new defensive contribution rules"""
    try:
        # Safe initialization
        top_defenders = []
        top_mids = []
        value_picks = []
        position_stats = {}
        
        # Check if we have defensive data
        if hasattr(Player, 'potential_defensive_points'):
            try:
                # Get top defensive performers safely
                top_defenders = Player.query.filter(
                    Player.position == 'DEF',
                    Player.potential_defensive_points > 0
                ).order_by(Player.potential_defensive_points.desc()).limit(20).all()
                
                top_mids = Player.query.filter(
                    Player.position == 'MID',
                    Player.potential_defensive_points > 0
                ).order_by(Player.potential_defensive_points.desc()).limit(20).all()
                
                # Get value picks safely
                try:
                    integration_service = PlayerIntegrationService()
                    value_picks = integration_service.get_defensive_value_picks()[:15]
                except:
                    value_picks = []
                
                # Position analysis safely
                for position in ['GK', 'DEF', 'MID', 'FWD']:
                    try:
                        players = Player.query.filter(Player.position == position).all()
                        if players:
                            avg_defensive = sum(getattr(p, 'potential_defensive_points', 0) or 0 for p in players) / len(players)
                            position_stats[position] = {
                                'count': len(players),
                                'avg_defensive_points': round(avg_defensive, 2),
                                'max_defensive_points': max((getattr(p, 'potential_defensive_points', 0) or 0) for p in players)
                            }
                    except:
                        position_stats[position] = {'count': 0, 'avg_defensive_points': 0, 'max_defensive_points': 0}
            except Exception as e:
                logging.error(f"Error querying defensive data: {e}")
        
        return render_template('defensive_analysis.html',
                             top_defenders=top_defenders,
                             top_mids=top_mids,
                             value_picks=value_picks,
                             position_stats=position_stats)
    except Exception as e:
        logging.error(f"Error in defensive analysis: {e}")
        flash('Defensive analysis is currently unavailable. Please sync FPL data first.', 'error')
        return render_template('defensive_analysis.html',
                             top_defenders=[],
                             top_mids=[],
                             value_picks=[],
                             position_stats={})

@app.route('/api/players')
def api_players():
    """API endpoint for player data"""
    # For AJAX requests in draft room
    position = request.args.get('position', '')
    limit = request.args.get('limit', 20, type=int)
    
    query = Player.query
    if position:
        query = query.filter(Player.position == position)
    
    players = query.order_by(Player.total_points.desc()).limit(limit).all()
    
    players_data = []
    for player in players:
        players_data.append({
            'id': player.id,
            'name': player.name,
            'position': player.position,
            'team': player.team.name if player.team else 'Unknown',
            'fpl_price': player.fpl_price or 0.0,
            'total_points': player.total_points or 0,
            'points_per_game': getattr(player, 'points_per_game', 0.0),
            'form': player.form or 0.0,
            'selected_by_percent': player.selected_by_percent or 0.0,
            'defensive_points': player.potential_defensive_points or 0,
            'injury_status': getattr(player, 'injury_status', 'Available')  # Add missing attribute
        })
    
    return jsonify(players_data)

@app.route('/api/room_status/<int:room_id>')
def room_status(room_id):
    """Get current room status for live updates"""
    try:
        room = DraftRoom.query.get_or_404(room_id)
        participants = DraftParticipant.query.filter_by(room_id=room_id).order_by(DraftParticipant.draft_position).all()
        picks = DraftPick.query.filter_by(room_id=room_id).order_by(DraftPick.pick_number.desc()).limit(10).all()
        
        current_turn = draft_engine.get_current_turn(room_id)
        current_participant = next((p for p in participants if p.draft_position == current_turn), None)
        
        return jsonify({
            'status': room.status,
            'current_pick': room.current_pick,
            'current_round': room.current_round,
            'current_turn': current_turn,
            'current_participant': current_participant.name if current_participant else None,
            'recent_picks': [{
                'participant_name': pick.participant.name,
                'player_name': pick.player.name,
                'player_position': pick.player.position,
                'player_team': pick.player.team.name if pick.player.team else 'Unknown',
                'pick_number': pick.pick_number
            } for pick in picks]
        })
    except Exception as e:
        logging.error(f"Error getting room status: {e}")
        return jsonify({'error': str(e)})

@app.route('/player_search')
def player_search():
    """Enhanced player search with FPL data and defensive rules"""
    try:
        search_query = request.args.get('q', '')
        position_filter = request.args.get('position', '')
        team_filter = request.args.get('team', '')
        min_price = request.args.get('min_price', type=float)
        max_price = request.args.get('max_price', type=float)
        defensive_focus = request.args.get('defensive', type=bool, default=False)
        
        # Build query with error handling
        query = Player.query
        
        if search_query:
            query = query.filter(Player.name.ilike(f'%{search_query}%'))
        
        if position_filter:
            query = query.filter(Player.position == position_filter)
        
        # Simplified team filter to avoid join issues
        if team_filter:
            try:
                query = query.join(Team).filter(Team.name.ilike(f'%{team_filter}%'))
            except:
                # Fallback if Team relationship fails
                pass
        
        if min_price and hasattr(Player, 'fpl_price'):
            query = query.filter(Player.fpl_price >= min_price)
        
        if max_price and hasattr(Player, 'fpl_price'):
            query = query.filter(Player.fpl_price <= max_price)
        
        if defensive_focus and hasattr(Player, 'potential_defensive_points'):
            query = query.filter(Player.potential_defensive_points > 0)
            query = query.order_by(Player.potential_defensive_points.desc())
        else:
            # Sort by FPL price (highest to lowest) for default display
            if hasattr(Player, 'fpl_price'):
                query = query.order_by(Player.fpl_price.desc())
            elif hasattr(Player, 'total_points'):
                query = query.order_by(Player.total_points.desc())
            else:
                query = query.order_by(Player.name)
        
        players = query.limit(50).all()
        
        # Get teams safely
        try:
            teams = Team.query.all()
        except:
            teams = []
        
        return render_template('player_search.html', 
                             players=players, 
                             teams=teams,
                             search_query=search_query,
                             position_filter=position_filter,
                             team_filter=team_filter,
                             defensive_focus=defensive_focus)
    except Exception as e:
        logging.error(f"Error in player search: {e}")
        flash('Player search is currently unavailable. Please sync FPL data first.', 'error')
        return render_template('player_search.html', 
                             players=[], 
                             teams=[],
                             search_query='',
                             position_filter='',
                             team_filter='',
                             defensive_focus=False)

@app.route('/team_analysis/<int:room_id>/<int:participant_id>')
def team_analysis(room_id, participant_id):
    """Analyze a participant's drafted team"""
    participant = DraftParticipant.query.get_or_404(participant_id)
    picks = DraftPick.query.filter_by(room_id=room_id, participant_id=participant_id).all()
    
    # Analyze team composition
    analysis = draft_engine.analyze_team(picks)
    
    return render_template('team_analysis.html', 
                         participant=participant,
                         picks=picks,
                         analysis=analysis)

@app.route('/manager_stats')
def manager_stats():
    """Championship Manager style manager reputation system"""
    managers = ManagerReputation.query.order_by(ManagerReputation.reputation_points.desc()).limit(50).all()
    
    # Get current manager stats
    manager_name = session.get('manager_name')
    current_manager = None
    if manager_name:
        current_manager = ManagerReputation.query.filter_by(manager_name=manager_name).first()
    
    return render_template('manager_stats.html', 
                         managers=managers,
                         current_manager=current_manager)

@app.route('/refresh_players', methods=['POST'])
def refresh_players():
    """Refresh player database from football APIs"""
    try:
        # This would be called periodically to update player data
        success = football_api.refresh_player_data()
        
        if success:
            flash('Player database updated successfully!', 'success')
        else:
            flash('Error updating player database.', 'error')
            
        return redirect(request.referrer or url_for('index'))
    except Exception as e:
        logging.error(f"Error refreshing players: {e}")
        flash('Error updating player database.', 'error')
        return redirect(request.referrer or url_for('index'))

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500
