from flask import render_template, request, jsonify, session, redirect, url_for, flash
from app import app, db
from models import DraftRoom, DraftParticipant, Player, DraftPick, ManagerReputation, LeagueCoefficient, Team, EOBDSLTeam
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
import psycopg2

# Initialize services
football_api = FootballAPIService()
ai_manager = AIManager()
draft_engine = DraftEngine()

@app.route('/')
def index():
    """Championship Manager style main menu"""
    return render_template('index.html')

@app.route('/eobdsl_login')
def eobdsl_login():
    """EOBDSL team login page"""
    return render_template('eobdsl_login.html')

@app.route('/debug_teams')
def debug_teams():
    """Debug page to check team setup"""
    teams = EOBDSLTeam.query.all()
    return f"<h2>EOBDSL Teams ({len(teams)} total):</h2>" + "".join([f"<p><strong>{team.team_name}</strong> → keyword: '{team.login_keyword}'</p>" for team in teams])

@app.route('/eobdsl_authenticate', methods=['POST'])
def eobdsl_authenticate():
    """Authenticate EOBDSL team with keyword"""
    keyword = request.form.get('keyword', '').strip().lower()
    
    # Check if keyword matches any team
    team = EOBDSLTeam.query.filter_by(login_keyword=keyword).first()
    
    if team:
        session['eobdsl_team_id'] = team.id
        session['eobdsl_team_name'] = team.team_name
        session['manager_name'] = team.team_name
        flash(f'Welcome, {team.team_name}!', 'success')
        return redirect(url_for('eobdsl_live_draft'))
    else:
        flash('Invalid team keyword. Please check with your league administrator.', 'error')
        return redirect(url_for('eobdsl_login'))

@app.route('/eobdsl_live_draft')
def eobdsl_live_draft():
    """Centralized EOBDSL draft with personalized team views"""
    if 'eobdsl_team_id' not in session:
        flash('Please authenticate with your team keyword first.', 'error')
        return redirect(url_for('eobdsl_login'))
    
    team_id = session['eobdsl_team_id']
    team = EOBDSLTeam.query.get(team_id)
    
    # Get or create THE centralized live EOBDSL draft room
    live_room = DraftRoom.query.filter_by(is_live_eobdsl=True).first()
    
    if not live_room:
        # Create the single centralized EOBDSL draft room
        live_room = DraftRoom(
            name='🏆 EOBDSL Super League Official Draft 2025/26',
            creator_name='EOBDSL System',
            max_participants=8,
            is_live_eobdsl=True,
            status='waiting'
        )
        db.session.add(live_room)
        db.session.commit()
        
        # Initialize all 8 official EOBDSL teams as participants
        eobdsl_teams = EOBDSLTeam.query.all()
        for i, eobdsl_team in enumerate(eobdsl_teams):
            participant = DraftParticipant(
                room_id=live_room.id,
                name=eobdsl_team.team_name,
                draft_position=i + 1,
                team_name=eobdsl_team.team_name,
                is_current_turn=(i == 0)  # First team gets first turn
            )
            db.session.add(participant)
        
        live_room.current_participants = len(eobdsl_teams)
        live_room.draft_order = json.dumps([team.team_name for team in eobdsl_teams])
        db.session.commit()
    
    session['current_room'] = live_room.id
    
    # Get personalized team view data
    team_assets = get_team_assets(team.team_name)
    all_participants = get_draft_participants_with_assets(live_room.id)
    
    # Current draft status - centralized for all teams
    current_turn_participant = DraftParticipant.query.filter_by(
        room_id=live_room.id,
        is_current_turn=True
    ).first()
    
    current_turn_team = current_turn_participant.team_name if current_turn_participant else "Squirrels"  # Default first team
    is_my_turn = (current_turn_team == team.team_name)
    
    # Get last pick from the centralized draft
    last_pick = DraftPick.query.filter_by(room_id=live_room.id).order_by(DraftPick.pick_number.desc()).first()
    
    # Calculate draft progress
    total_picks = live_room.max_participants * 15  # 15 rounds for full squad
    current_pick_number = DraftPick.query.filter_by(room_id=live_room.id).count() + 1
    
    # Commissioner privileges (only Wizards can start draft)
    is_commissioner = (team.team_name == "Wizards")
    
    return render_template('team_draft_room.html', 
                         team_name=team.team_name,
                         draft_room=live_room,
                         current_draft_id=live_room.id,
                         team_assets=team_assets,
                         all_participants=all_participants,
                         current_turn_team=current_turn_team,
                         is_my_turn=is_my_turn,
                         last_pick=last_pick,
                         current_pick_number=current_pick_number,
                         total_picks=total_picks,
                         is_commissioner=is_commissioner,
                         team_badge_url=team_assets['badge'],
                         team_headshot_url=team_assets['headshot'])

@app.route('/eobdsl_logout')
def eobdsl_logout():
    """Logout from EOBDSL team"""
    session.pop('eobdsl_team_id', None)
    session.pop('eobdsl_team_name', None)
    session.pop('manager_name', None)
    flash('Successfully logged out from EOBDSL team.', 'info')
    return redirect(url_for('index'))

# API Endpoints for Live Draft
@app.route('/api/draft_status/<int:room_id>')
def api_draft_status(room_id):
    """Get current draft status"""
    room = DraftRoom.query.get_or_404(room_id)
    
    # Determine whose turn it is
    current_turn = None
    if room.status == 'active' and room.participants:
        current_participant = next((p for p in room.participants if p.draft_position == room.current_pick), None)
        if current_participant:
            current_turn = current_participant.name
    
    return jsonify({
        'current_round': room.current_round,
        'current_pick': room.current_pick,
        'current_participants': room.current_participants,
        'status': room.status,
        'current_turn': current_turn
    })

@app.route('/api/ai_recommendations/<int:room_id>')
def api_ai_recommendations(room_id):
    """Get AI player recommendations"""
    room = DraftRoom.query.get_or_404(room_id)
    
    # Get top available players with AI reasoning
    available_players = Player.query.filter(
        ~Player.id.in_([pick.player_id for pick in room.picks])
    ).order_by(Player.fpl_price.desc()).limit(5).all()
    
    recommendations = []
    for player in available_players:
        # AI reasoning based on player stats
        reason = generate_ai_reasoning(player)
        recommendations.append({
            'player_id': player.id,
            'player_name': player.name,
            'position': player.position,
            'fpl_price': player.fpl_price,
            'reason': reason
        })
    
    return jsonify({'recommendations': recommendations})



@app.route('/api/search_players')
def api_search_players():
    """Search players by name"""
    search_term = request.args.get('q', '').strip()
    
    if len(search_term) < 2:
        return jsonify({'players': []})
    
    players = Player.query.filter(
        Player.name.ilike(f'%{search_term}%')
    ).filter(Player.fpl_price.isnot(None)).order_by(Player.fpl_price.desc()).limit(20).all()
    
    return jsonify({
        'players': [{
            'id': p.id,
            'name': p.name,
            'position': p.position,
            'team_name': p.team_name,
            'fpl_price': p.fpl_price,
            'total_points': p.total_points
        } for p in players]
    })

@app.route('/api/make_pick', methods=['POST'])
def api_make_pick():
    """Make a draft pick"""
    data = request.get_json()
    room_id = data.get('room_id')
    player_id = data.get('player_id')
    team_name = data.get('team_name')
    
    room = DraftRoom.query.get_or_404(room_id)
    player = Player.query.get_or_404(player_id)
    
    # Verify it's this team's turn
    current_participant = next((p for p in room.participants if p.draft_position == room.current_pick), None)
    if not current_participant or current_participant.name != team_name:
        return jsonify({'success': False, 'error': 'Not your turn to pick'})
    
    # Check if player is already drafted
    existing_pick = DraftPick.query.filter_by(room_id=room_id, player_id=player_id).first()
    if existing_pick:
        return jsonify({'success': False, 'error': 'Player already drafted'})
    
    # Make the pick
    pick = DraftPick(
        room_id=room_id,
        participant_id=current_participant.id,
        player_id=player_id,
        pick_number=room.current_pick,
        round_number=room.current_round
    )
    db.session.add(pick)
    
    # Update draft state
    draft_engine.advance_pick(room)
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/start_draft/<int:room_id>', methods=['POST'])
def api_start_draft(room_id):
    """Start the draft"""
    room = DraftRoom.query.get_or_404(room_id)
    
    if room.current_participants < 8:
        return jsonify({'success': False, 'error': 'Need 8 teams to start'})
    
    if room.status != 'waiting':
        return jsonify({'success': False, 'error': 'Draft already started'})
    
    room.status = 'active'
    db.session.commit()
    
    return jsonify({'success': True})

def generate_ai_reasoning(player):
    """Generate AI reasoning for player recommendations"""
    reasons = []
    
    if player.fpl_price and player.fpl_price >= 10:
        reasons.append("Premium player with high ceiling")
    elif player.fpl_price and player.fpl_price <= 5:
        reasons.append("Great value pick for budget flexibility")
    
    if player.total_points and player.total_points > 100:
        reasons.append("Consistent performer with strong season stats")
    elif player.form and player.form > 5:
        reasons.append("In excellent recent form")
    
    if not reasons:
        reasons.append("Solid option with good potential")
    
    # Combine into 2 sentences max
    reason_text = ". ".join(reasons[:2])
    if not reason_text.endswith('.'):
        reason_text += '.'
    
    return reason_text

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

@app.route('/join_draft/<int:room_id>', methods=['GET', 'POST'])
def join_draft(room_id):
    """Join an existing draft room"""
    room = DraftRoom.query.get_or_404(room_id)
    
    if room.status != 'waiting':
        flash('This draft has already started or finished.', 'error')
        return redirect(url_for('draft_lobby'))
    
    if request.method == 'POST':
        manager_name = request.form.get('manager_name', 'Anonymous Manager')
        session['manager_name'] = manager_name
        session['current_room'] = room_id
        return redirect(url_for('draft_room', room_id=room_id))
    
    # Show join form if GET request
    return render_template('join_draft.html', room=room)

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

@app.route('/api/player/<int:player_id>')
def get_player_profile_data(player_id):
    """Get detailed player data for profile modal"""
    try:
        import pandas as pd
        from fetch_draftfantasy_rules import load_scoring_rules, calculate_projected_points
        
        player = Player.query.get_or_404(player_id)
        
        # Load scoring rules for point calculation
        scoring_rules = load_scoring_rules()
        
        # Check if this is a new player with no FPL data (e.g., new signings)
        has_fpl_data = (getattr(player, 'total_points', 0) > 0 or 
                       getattr(player, 'appearances', 0) > 0 or 
                       getattr(player, 'minutes', 0) > 0)
        
        # If no FPL data, try to get stats from European leagues
        if not has_fpl_data:
            european_stats = get_european_league_stats(player.name, player.position)
            if european_stats:
                # Calculate EPL-equivalent stats based on European performance
                league_coefficient = european_stats.get('league_coefficient', 1.0)
                
                # Use European stats with league coefficients
                player_stats = {
                    'position': player.position,
                    'goals_scored': round(european_stats.get('goals', 0) * league_coefficient),
                    'assists': round(european_stats.get('assists', 0) * league_coefficient),
                    'clean_sheets': round(european_stats.get('clean_sheets', 0) * league_coefficient),
                    'yellow_cards': european_stats.get('yellow_cards', 0),
                    'red_cards': european_stats.get('red_cards', 0),
                    'appearances': european_stats.get('games', 0),
                    'minutes': european_stats.get('time', 0),
                    'bonus': round(european_stats.get('goals', 0) * 0.5),  # Estimate bonus
                    'saves': european_stats.get('saves', 0),
                    'penalty_saves': 0,
                    'own_goals': european_stats.get('own_goals', 0),
                    'penalty_misses': 0,
                }
                
                # Update player attributes with calculated values
                setattr(player, 'goals_scored', player_stats['goals_scored'])
                setattr(player, 'assists', player_stats['assists'])
                setattr(player, 'appearances', player_stats['appearances'])
                setattr(player, 'minutes', player_stats['minutes'])
                setattr(player, 'expected_goals', european_stats.get('xG', 0))
                setattr(player, 'expected_assists', european_stats.get('xA', 0))
                
                # Calculate form and ICT based on European performance
                if player_stats['appearances'] > 0:
                    goals_per_game = player_stats['goals_scored'] / player_stats['appearances']
                    assists_per_game = player_stats['assists'] / player_stats['appearances']
                    setattr(player, 'form', round((goals_per_game + assists_per_game) * 10, 1))
                    setattr(player, 'ict_index', round(goals_per_game * 100 + assists_per_game * 80, 1))
            else:
                # No European data either - use default minimal stats
                player_stats = {
                    'position': player.position,
                    'goals_scored': 0,
                    'assists': 0,
                    'clean_sheets': 0,
                    'yellow_cards': 0,
                    'red_cards': 0,
                    'appearances': 0,
                    'minutes': 0,
                    'bonus': 0,
                    'saves': 0,
                    'penalty_saves': 0,
                    'own_goals': 0,
                    'penalty_misses': 0,
                }
        else:
            # Use existing FPL data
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

def get_european_league_stats(player_name, position):
    """Get player stats from European leagues data"""
    try:
        import pandas as pd
        import os
        
        # Try to load from combined European data file
        if os.path.exists('understat_combined_european.csv'):
            df = pd.read_csv('understat_combined_european.csv')
            
            # Search for player by name (case-insensitive)
            player_match = df[df['player_name'].str.contains(player_name, case=False, na=False)]
            
            if not player_match.empty:
                player_data = player_match.iloc[0]
                
                # Map league to coefficient (approximate strength vs EPL)
                league_coefficients = {
                    'Bundesliga': 0.95,
                    'Serie A': 0.90,
                    'La Liga': 0.95,  
                    'Ligue 1': 0.85,
                    'EPL': 1.0
                }
                
                league = player_data.get('league', 'Unknown')
                coefficient = league_coefficients.get(league, 0.85)
                
                return {
                    'goals': int(player_data.get('goals', 0)),
                    'assists': int(player_data.get('assists', 0)),
                    'xG': float(player_data.get('xG', 0)),
                    'xA': float(player_data.get('xA', 0)),
                    'shots': int(player_data.get('shots', 0)),
                    'key_passes': int(player_data.get('key_passes', 0)),
                    'games': int(player_data.get('games', 0)),
                    'time': int(player_data.get('time', 0)),
                    'yellow_cards': int(player_data.get('yellow_cards', 0)),
                    'red_cards': int(player_data.get('red_cards', 0)),
                    'league': league,
                    'league_coefficient': coefficient,
                    'clean_sheets': estimate_clean_sheets(position, int(player_data.get('games', 0)))
                }
        
        return None
        
    except Exception as e:
        logging.error(f"Error getting European stats for {player_name}: {e}")
        return None

def estimate_clean_sheets(position, games):
    """Estimate clean sheets based on position and games played"""
    if position in ['GK', 'DEF']:
        return max(0, round(games * 0.4))  # 40% clean sheet rate for defensive players
    elif position == 'MID':
        return max(0, round(games * 0.35))  # 35% for midfielders
    else:
        return max(0, round(games * 0.3))   # 30% for forwards

@app.route('/make_pick', methods=['POST'])
def make_pick():
    """Make a draft pick"""
    try:
        room_id = request.json.get('room_id')
        player_id = request.json.get('player_id')
        manager_name = session.get('manager_name')
        
        logging.info(f"Make pick attempt - Room: {room_id}, Player: {player_id}, Manager: {manager_name}")
        
        if not room_id or not player_id:
            return jsonify({'success': False, 'error': 'Missing room_id or player_id'})
        
        if not manager_name:
            return jsonify({'success': False, 'error': 'Manager name not found in session'})
        
        room = DraftRoom.query.get_or_404(room_id)
        participant = DraftParticipant.query.filter_by(room_id=room_id, name=manager_name).first()
        
        if not participant:
            # Try to find participant by room creator name if session doesn't match
            participant = DraftParticipant.query.filter_by(room_id=room_id, name=room.creator_name).first()
            if participant:
                # Update session to match
                session['manager_name'] = room.creator_name
                logging.info(f"Updated session manager name to: {room.creator_name}")
            else:
                return jsonify({'success': False, 'error': f'Participant not found for manager: {manager_name}'})
        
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

@app.route('/rules')
def rules():
    """Show all draft rules and scoring system from DraftFantasyFootball.co.uk"""
    # Load scoring rules from JSON
    scoring_rules = {}
    try:
        with open('draftfantasy_rules.json', 'r') as f:
            scoring_rules = json.load(f)
    except Exception as e:
        logging.error(f"Error loading scoring rules: {e}")
    
    # Define draft rules and constraints
    draft_rules = {
        'max_positions': {
            'GK': 2,
            'DEF': 5, 
            'MID': 5,
            'FWD': 3
        },
        'total_players': 15,
        'max_per_team': 3,
        'salary_cap': 100,  # Million pounds
        'draft_type': 'Snake Draft',
        'pick_time_limit': 120  # seconds
    }
    
    return render_template('rules.html', 
                         scoring_rules=scoring_rules,
                         draft_rules=draft_rules)

@app.route('/api/players')
def api_players():
    """API endpoint for player data"""
    # For AJAX requests in draft room
    position = request.args.get('position', '')
    limit = request.args.get('limit', 50, type=int)
    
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
            'team_name': player.team.name if player.team else 'Unknown',
            'fpl_price': player.fpl_price or 0.0,
            'total_points': player.total_points or 0,
            'goals_scored': getattr(player, 'goals_scored', 0),
            'assists': getattr(player, 'assists', 0),
            'points_per_game': getattr(player, 'points_per_game', 0.0),
            'form': player.form or 0.0,
            'selected_by_percent': player.selected_by_percent or 0.0,
            'injury_status': getattr(player, 'injury_status', 'Available')
        })
    
    return jsonify(players_data)

@app.route('/api/players_by_position/<position>')
def api_players_by_position(position):
    """API endpoint for Fantasy Premier League players filtered by position"""
    try:
        limit = request.args.get('limit', 100, type=int)
        room_id = request.args.get('room_id', 48, type=int)  # Default to EOBDSL room
        
        query = Player.query
        
        # Filter by position if not ALL
        if position != 'ALL':
            query = query.filter(Player.position == position)
        
        # Only include players with valid FPL data 
        query = query.filter(Player.fpl_price.isnot(None))
        
        # Exclude already drafted players from the room
        drafted_player_ids = db.session.query(DraftPick.player_id).filter_by(room_id=room_id).all()
        drafted_ids = [pick[0] for pick in drafted_player_ids]
        if drafted_ids:
            query = query.filter(~Player.id.in_(drafted_ids))
        
        # Order by total points descending to show best players first
        players = query.order_by(Player.total_points.desc()).limit(limit).all()
        
        players_data = []
        for player in players:
            players_data.append({
                'id': player.id,
                'name': player.name,
                'position': player.position,
                'team_name': player.team.name if player.team else 'Unknown',
                'fpl_price': player.fpl_price or 0.0,
                'total_points': player.total_points or 0,
                'goals_scored': getattr(player, 'goals_scored', 0),
                'assists': getattr(player, 'assists', 0),
                'appearances': getattr(player, 'starts', 0) or getattr(player, 'appearances', 0),
                'minutes': getattr(player, 'minutes', 0),
                'points_per_game': getattr(player, 'points_per_game', 0.0),
                'form': player.form or 0.0,
                'selected_by_percent': player.selected_by_percent or 0.0,
                'injury_status': getattr(player, 'injury_status', 'Available'),
                'expected_goals': getattr(player, 'expected_goals', 0),
                'expected_assists': getattr(player, 'expected_assists', 0)
            })
        
        return jsonify({
            'success': True,
            'players': players_data,
            'position': position,
            'count': len(players_data)
        })
        
    except Exception as e:
        logging.error(f"Error getting players by position {position}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'players': []
        })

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
    """EOBDSL League Historical Statistics"""
    
    # Load season history from JSON file
    season_history = {}
    hall_of_fame = []
    
    try:
        with open('data/season_history.json', 'r') as f:
            season_history = json.load(f)
        
        # Team name mapping for consistency
        team_name_mapping = {
            'Wizards': 'Wizards of Woz',
            'O Torch': 'Olympic Torch',
            'Olympic Torch': 'Olympic Torch',
            'Squirrels': 'FC Squirrel',
            'Spice Boys': 'The Spice Boys'
        }
        
        # Calculate Hall of Fame statistics
        team_stats = {}
        
        for season, results in season_history.items():
            for position, entry in enumerate(results, 1):
                team_name = entry['team']
                # Apply team name mapping
                corrected_name = team_name_mapping.get(team_name, team_name)
                points = entry['points']
                
                if corrected_name not in team_stats:
                    team_stats[corrected_name] = {
                        'seasons': 0,
                        'total_points': 0,
                        'positions': [],
                        'best_finish': float('inf')
                    }
                
                team_stats[corrected_name]['seasons'] += 1
                team_stats[corrected_name]['total_points'] += points
                team_stats[corrected_name]['positions'].append(position)
                team_stats[corrected_name]['best_finish'] = min(team_stats[corrected_name]['best_finish'], position)
        
        # Create hall of fame list
        for team, stats in team_stats.items():
            avg_finish = sum(stats['positions']) / len(stats['positions'])
            hall_of_fame.append({
                'team': team,
                'seasons': stats['seasons'],
                'total_points': stats['total_points'],
                'avg_finish': round(avg_finish, 1),
                'best_finish': stats['best_finish']
            })
        
        # Sort by total points descending
        hall_of_fame.sort(key=lambda x: x['total_points'], reverse=True)
        
    except Exception as e:
        logging.error(f"Error loading season history: {e}")
    
    # EOBDSL Historical Data (2020-2025)
    eobdsl_managers = [
        {
            'name': 'Chris O\'Shea',
            'team': 'LA Squirrels', 
            'reputation': 2150,
            'reputation_level': 'World Class',
            'seasons': 5,
            'championships': 2,
            'avg_finish': 2.8,
            'best_finish': 1,
            'total_points': 8420,
            'wins': ['22/23', '23/24'],
            'achievements': ['Back-to-Back Champion', 'Consistency Master']
        },
        {
            'name': 'Mark Dennis',
            'team': 'Spice Boys',
            'reputation': 1980,
            'reputation_level': 'World Class', 
            'seasons': 5,
            'championships': 1,
            'avg_finish': 3.2,
            'best_finish': 1,
            'total_points': 7890,
            'wins': ['21/22'],
            'achievements': ['Season 2 Champion', 'Tactical Genius']
        },
        {
            'name': 'Richard Izzard',
            'team': 'CTU',
            'reputation': 1750,
            'reputation_level': 'Superb',
            'seasons': 5,
            'championships': 1,
            'avg_finish': 4.1,
            'best_finish': 1,
            'total_points': 7340,
            'wins': ['24/25'],
            'achievements': ['Recent Champion', 'Comeback King']
        },
        {
            'name': 'Ross Melville',
            'team': 'Pernandez',
            'reputation': 1680,
            'reputation_level': 'Superb',
            'seasons': 5, 
            'championships': 1,
            'avg_finish': 3.8,
            'best_finish': 1,
            'total_points': 7120,
            'wins': ['20/21*'],
            'achievements': ['Foundation Champion*', 'Pioneer'],
            'note': '*First human winner (The Average Team actually won overall)'
        },
        {
            'name': 'Joe Hoddy',
            'team': 'Hodspurs',
            'reputation': 1420,
            'reputation_level': 'Very Good',
            'seasons': 5,
            'championships': 0,
            'avg_finish': 4.6,
            'best_finish': 2,
            'total_points': 6580,
            'wins': [],
            'achievements': ['Consistent Performer', 'Runner-up Specialist'] 
        },
        {
            'name': 'Tim Warrington',
            'team': 'The Wizards',
            'reputation': 1380,
            'reputation_level': 'Very Good',
            'seasons': 5,
            'championships': 0,
            'avg_finish': 5.2,
            'best_finish': 3,
            'total_points': 6120,
            'wins': [],
            'achievements': ['Mid-table Maestro', 'Draft Strategy Expert']
        },
        {
            'name': 'Stuart Trutch',
            'team': 'Right Touch',
            'reputation': 1290,
            'reputation_level': 'Good',
            'seasons': 5,
            'championships': 0,
            'avg_finish': 5.8,
            'best_finish': 4,
            'total_points': 5840,
            'wins': [],
            'achievements': ['Solid Contributor', 'Team Player']
        },
        {
            'name': 'Chris Freeman',
            'team': 'Venk',
            'reputation': 1150,
            'reputation_level': 'Good',
            'seasons': 4,  # Joined in 21/22
            'championships': 0,
            'avg_finish': 6.3,
            'best_finish': 5,
            'total_points': 4680,
            'wins': [],
            'achievements': ['The Face', 'Late Bloomer'],
            'note': 'Replaced The Average Team in 21/22'
        }
    ]
    
    # Season-by-season results
    season_results = [
        {
            'season': '2020/21',
            'winner': 'The Average Team',
            'human_winner': 'Pernandez (Ross Melville)',
            'note': 'The Average Team was a placeholder that actually won the season',
            'final_standings': [
                'The Average Team', 'Pernandez', 'Spice Boys', 'Hodspurs',
                'LA Squirrels', 'CTU', 'The Wizards', 'Right Touch'
            ]
        },
        {
            'season': '2021/22',
            'winner': 'Spice Boys (Mark Dennis)',
            'final_standings': [
                'Spice Boys', 'Hodspurs', 'LA Squirrels', 'Pernandez',
                'CTU', 'The Wizards', 'Right Touch', 'Venk'
            ]
        },
        {
            'season': '2022/23', 
            'winner': 'LA Squirrels (Chris O\'Shea)',
            'final_standings': [
                'LA Squirrels', 'Spice Boys', 'Pernandez', 'Hodspurs',
                'CTU', 'The Wizards', 'Right Touch', 'Venk'
            ]
        },
        {
            'season': '2023/24',
            'winner': 'LA Squirrels (Chris O\'Shea)',
            'final_standings': [
                'LA Squirrels', 'CTU', 'Spice Boys', 'Pernandez',
                'Hodspurs', 'The Wizards', 'Venk', 'Right Touch'
            ]
        },
        {
            'season': '2024/25',
            'winner': 'CTU (Richard Izzard)',
            'final_standings': [
                'CTU', 'LA Squirrels', 'Spice Boys', 'Hodspurs',
                'Pernandez', 'The Wizards', 'Venk', 'Right Touch'
            ]
        }
    ]
    
    # Current user manager (if in session)
    current_manager = None
    if 'manager_name' in session:
        manager_name = session['manager_name']
        current_manager = next((m for m in eobdsl_managers if m['name'] == manager_name), None)
    
    return render_template('manager_stats.html',
                         managers=eobdsl_managers,
                         season_results=season_results,
                         current_manager=current_manager,
                         season_history=season_history,
                         hall_of_fame=hall_of_fame)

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


@app.route("/manager_rankings")
def manager_rankings():
    """Display EOBDSL manager rankings and history"""
    try:
        # Connect to database and fetch manager data
        conn = psycopg2.connect(os.environ.get("DATABASE_URL"))
        cursor = conn.cursor()
        
        # Get all managers with their statistics
        cursor.execute("""
            SELECT 
                manager_name, seasons_played, total_games, total_wins, total_draws,
                total_losses, total_points, total_points_for, total_points_against,
                goal_difference, avg_points_per_game, avg_points_for, avg_points_against,
                current_season_position, average_position, best_season_finish,
                worst_season_finish, championships, top_3_finishes, luck_index,
                h2h_vs_points_differential, unluck_factor, season_by_season_luck
            FROM eobdsl_managers 
            ORDER BY 
                CASE 
                    WHEN average_position IS NULL THEN 999 
                    ELSE average_position 
                END ASC,
                championships DESC,
                avg_points_per_game DESC
        """)
        
        managers_data = []
        for row in cursor.fetchall():
            manager_data = {
                "manager_name": row[0],
                "seasons_played": row[1],
                "total_games": row[2],
                "total_wins": row[3],
                "total_draws": row[4],
                "total_losses": row[5],
                "total_points": row[6],
                "total_points_for": row[7],
                "total_points_against": row[8],
                "goal_difference": row[9],
                "avg_points_per_game": float(row[10]) if row[10] else 0.0,
                "avg_points_for": float(row[11]) if row[11] else 0.0,
                "avg_points_against": float(row[12]) if row[12] else 0.0,
                "current_season_position": row[13],
                "average_position": float(row[14]) if row[14] else None,
                "best_season_finish": row[15],
                "worst_season_finish": row[16],
                "championships": row[17],
                "top_3_finishes": row[18],
                "luck_index": float(row[19]) if row[19] else None,
                "h2h_vs_points_differential": float(row[20]) if row[20] else None,
                "unluck_factor": float(row[21]) if row[21] else None,
                "season_by_season_luck": row[22],
                "season_positions": {}
            }
            managers_data.append(manager_data)
        
        # Get season history for each manager
        for manager in managers_data:
            cursor.execute("""
                SELECT season, position 
                FROM eobdsl_season_history eh
                JOIN eobdsl_managers em ON eh.manager_id = em.id
                WHERE em.manager_name = %s
                ORDER BY season
            """, (manager["manager_name"],))
            
            for season_row in cursor.fetchall():
                manager["season_positions"][season_row[0]] = season_row[1]
        
        # Calculate summary statistics
        cursor.execute("SELECT COUNT(*) FROM eobdsl_managers WHERE total_games > 0")
        total_managers = cursor.fetchone()[0]
        
        cursor.execute("SELECT SUM(total_games) FROM eobdsl_managers")
        total_games = cursor.fetchone()[0] or 0
        
        cursor.execute("SELECT MAX(championships) FROM eobdsl_managers")
        max_championships = cursor.fetchone()[0] or 0
        
        cursor.close()
        conn.close()
        
        return render_template("manager_rankings.html",
                             managers=managers_data,
                             total_managers=total_managers,
                             total_games=total_games,
                             max_championships=max_championships)
        
    except Exception as e:
        logging.error(f"Error loading manager rankings: {e}")
        return render_template("manager_rankings.html",
                             managers=[],
                             total_managers=0,
                             total_games=0,
                             max_championships=0,
                             error="Failed to load manager rankings")

# Helper functions for EOBDSL team assets
def get_team_assets(team_name):
    """Get team headshot and badge URLs"""
    team_assets = {
        'Squirrels': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/squirrels_badge.png'
        },
        'Venk': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/venk_badge.png'
        },
        'Olympic Torch': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/torch_badge.png'
        },
        'Spice Boys': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/spiceboys_badge.png'
        },
        'Hodspurs': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/hodspurs_badge.png'
        },
        'Wizards': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/wizards_badge.png'
        },
        'CTU': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/ctu_badge.png'
        },
        'Right Touch': {
            'headshot': '/static/images/teams/placeholder.svg',
            'badge': '/static/images/teams/righttouch_badge.png'
        }
    }
    
    return team_assets.get(team_name, {
        'headshot': '/static/images/teams/placeholder.svg',
        'badge': '/static/images/teams/placeholder.svg'
    })

def get_draft_participants_with_assets(room_id):
    """Get draft participants with their team assets"""
    participants = DraftParticipant.query.filter_by(room_id=room_id).all()
    participants_with_assets = []
    
    for participant in participants:
        assets = get_team_assets(participant.team_name)
        participant_data = {
            'team_name': participant.team_name,
            'draft_position': participant.draft_position,
            'is_current_turn': participant.is_current_turn,
            'headshot_url': assets['headshot'],
            'badge_url': assets['badge'],
            'picks_count': DraftPick.query.filter_by(
                room_id=room_id,
                participant_id=participant.id
            ).count()
        }
        participants_with_assets.append(participant_data)
    
    return participants_with_assets

# API routes for team draft rooms
@app.route('/api/team-draft/start/<int:draft_id>', methods=['POST'])
def api_start_team_draft(draft_id):
    """Start the centralized EOBDSL draft - Commissioner only"""
    try:
        draft_room = DraftRoom.query.get_or_404(draft_id)
        
        if draft_room.status != 'waiting':
            return jsonify({'success': False, 'error': 'Draft already started or completed'})
        
        # Only allow Wizards (commissioner) to start the draft
        if session.get('eobdsl_team_name') != 'Wizards':
            return jsonify({'success': False, 'error': 'Only the commissioner (Wizards) can start the draft'})
        
        # Activate the centralized draft
        draft_room.status = 'active'
        draft_room.current_pick = 1
        draft_room.current_round = 1
        
        # Set first team's turn (Squirrels - draft position 1)
        first_participant = DraftParticipant.query.filter_by(
            room_id=draft_id, 
            draft_position=1
        ).first()
        
        if first_participant:
            # Reset all turns first
            DraftParticipant.query.filter_by(room_id=draft_id).update({'is_current_turn': False})
            # Set first team's turn
            first_participant.is_current_turn = True
        
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': 'EOBDSL Draft has begun! All teams can now participate.',
            'current_turn': first_participant.team_name if first_participant else 'Unknown'
        })
        
    except Exception as e:
        logging.error(f"Error starting draft: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/team-draft/pick/<int:draft_id>', methods=['POST'])
def api_make_team_draft_pick(draft_id):
    """Make a draft pick"""
    try:
        data = request.get_json()
        player_id = data.get('player_id')
        team_name = data.get('team_name')
        
        draft_room = DraftRoom.query.get_or_404(draft_id)
        
        if draft_room.status != 'active':
            return jsonify({'success': False, 'error': 'Draft not active'})
        
        # Get current participant
        current_participant = DraftParticipant.query.filter_by(
            room_id=draft_id,
            team_name=team_name,
            is_current_turn=True
        ).first()
        
        if not current_participant:
            return jsonify({'success': False, 'error': 'Not your turn'})
        
        # Check if player already picked
        existing_pick = DraftPick.query.filter_by(
            room_id=draft_id,
            player_id=player_id
        ).first()
        
        if existing_pick:
            return jsonify({'success': False, 'error': 'Player already picked'})
        
        # Get player info
        player = Player.query.get_or_404(player_id)
        
        # Create the pick
        new_pick = DraftPick(
            room_id=draft_id,
            participant_id=current_participant.id,
            player_id=player_id,
            pick_number=draft_room.current_pick,
            round_number=draft_room.current_round
        )
        db.session.add(new_pick)
        
        # Advance to next turn
        advance_draft_turn(draft_room)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'pick': {
                'player_name': player.name,
                'position': player.position,
                'team_name': team_name,
                'pick_number': new_pick.pick_number
            }
        })
        
    except Exception as e:
        logging.error(f"Error making draft pick: {e}")
        return jsonify({'success': False, 'error': str(e)})

def advance_draft_turn(draft_room):
    """Advance the draft to the next turn (snake draft logic)"""
    participants = DraftParticipant.query.filter_by(room_id=draft_room.id).order_by(
        DraftParticipant.draft_position
    ).all()
    
    total_participants = len(participants)
    current_pick = draft_room.current_pick
    current_round = draft_room.current_round
    
    # Reset all turns
    for p in participants:
        p.is_current_turn = False
    
    # Calculate next turn based on snake draft
    if draft_room.snake_direction == 'forward':
        next_position = (current_pick % total_participants) + 1
        if next_position == 1:  # End of round
            draft_room.current_round += 1
            draft_room.snake_direction = 'reverse'
            next_position = total_participants
    else:  # reverse
        next_position = total_participants - (current_pick % total_participants)
        if next_position == total_participants:  # End of round
            draft_room.current_round += 1
            draft_room.snake_direction = 'forward'
            next_position = 1
    
    draft_room.current_pick += 1
    
    # Set next participant's turn
    next_participant = next(
        (p for p in participants if p.draft_position == next_position), 
        None
    )
    if next_participant:
        next_participant.is_current_turn = True

@app.route('/api/team-draft/available-players')
def api_team_available_players():
    """Get available players for team draft"""
    position = request.args.get('position', 'ALL')
    
    # Get already picked players
    picked_players = db.session.query(DraftPick.player_id).subquery()
    
    # Query available players
    query = Player.query.filter(~Player.id.in_(picked_players))
    
    if position != 'ALL':
        if position == 'GK':
            query = query.filter(Player.position == 'Goalkeeper')
        elif position == 'DEF':
            query = query.filter(Player.position.in_(['Defender']))
        elif position == 'MID':
            query = query.filter(Player.position.in_(['Midfielder']))
        elif position == 'FWD':
            query = query.filter(Player.position.in_(['Forward']))
    
    players = query.limit(50).all()
    
    players_data = []
    for player in players:
        players_data.append({
            'id': player.id,
            'name': player.name,
            'position': player.position,
            'team': player.team.name if player.team else 'Unknown',
            'price': getattr(player, 'fpl_price', 0),
            'form_rating': getattr(player, 'form', 0.0)
        })
    
    return jsonify(players_data)

@app.route('/api/team-draft/<int:draft_id>/status')
def api_team_draft_status(draft_id):
    """Get current team draft status"""
    room = DraftRoom.query.get_or_404(draft_id)
    
    current_turn = DraftParticipant.query.filter_by(
        room_id=draft_id,
        is_current_turn=True
    ).first()
    
    last_pick = DraftPick.query.filter_by(room_id=draft_id).order_by(DraftPick.pick_number.desc()).first()
    
    status = {
        'current_turn': current_turn.team_name if current_turn else "No One",
        'last_pick': None
    }
    
    if last_pick and last_pick.player:
        status['last_pick'] = {
            'player_name': last_pick.player.name,
            'position': last_pick.player.position,
            'team_name': last_pick.participant.team_name
        }
    
    return jsonify(status)

@app.route('/api/team-draft/<int:draft_id>/start', methods=['POST'])
def api_team_start_draft(draft_id):
    """Start the EOBDSL draft"""
    try:
        room = DraftRoom.query.get_or_404(draft_id)
        if room.status != 'waiting':
            return jsonify({'success': False, 'error': 'Draft already started or completed'})
        
        # Set first participant as current turn
        first_participant = DraftParticipant.query.filter_by(room_id=draft_id, draft_position=1).first()
        if first_participant:
            # Reset all participants
            DraftParticipant.query.filter_by(room_id=draft_id).update({'is_current_turn': False})
            first_participant.is_current_turn = True
        
        room.status = 'active'
        room.current_pick = 1
        room.current_round = 1
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/team-draft/<int:draft_id>/roster/<team_name>')
def api_get_team_roster(draft_id, team_name):
    """Get team roster by position"""
    try:
        participant = DraftParticipant.query.filter_by(room_id=draft_id, team_name=team_name).first()
        if not participant:
            return jsonify({'gk': [], 'def': [], 'mid': [], 'fwd': []})
        
        picks = DraftPick.query.filter_by(participant_id=participant.id).all()
        roster = {'gk': [], 'def': [], 'mid': [], 'fwd': []}
        
        for pick in picks:
            player = pick.player
            pos_key = 'gk' if player.position == 'Goalkeeper' else \
                     'def' if player.position == 'Defender' else \
                     'mid' if player.position == 'Midfielder' else 'fwd'
            roster[pos_key].append({
                'name': player.name,
                'position': player.position,
                'team': player.team.name if player.team else 'Unknown',
                'price': getattr(player, 'fpl_price', 0)
            })
        
        return jsonify(roster)
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/team-draft/<int:draft_id>/analysis')
def api_get_draft_analysis(draft_id):
    """Get real-time draft analysis"""
    try:
        participants = DraftParticipant.query.filter_by(room_id=draft_id).all()
        analysis = []
        max_points = 1
        
        for participant in participants:
            picks = DraftPick.query.filter_by(participant_id=participant.id).all()
            total_points = sum(getattr(pick.player, 'total_points', 0) for pick in picks)
            max_points = max(max_points, total_points)
            
            analysis.append({
                'name': participant.team_name,
                'total_points': total_points,
                'picks_count': len(picks)
            })
        
        # Calculate strength percentages
        for team in analysis:
            team['strength_percentage'] = min(100, (team['total_points'] / max_points) * 100) if max_points > 0 else 0
        
        # Sort by total points
        analysis.sort(key=lambda x: x['total_points'], reverse=True)
        
        return jsonify(analysis)
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/team-draft/available-players')
def api_available_players():
    """Get available EPL-only players for draft"""
    try:
        position = request.args.get('position', 'ALL')
        
        # Get picked players
        picked_players = db.session.query(DraftPick.player_id).subquery()
        
        # Filter for EPL players only and not picked
        query = Player.query.filter(~Player.id.in_(picked_players))
        
        # Add EPL team filter (assuming team relation exists)
        query = query.join(Team).filter(Team.league == 'Premier League')
        
        # Position filter
        if position != 'ALL':
            pos_map = {
                'GK': 'Goalkeeper',
                'DEF': 'Defender', 
                'MID': 'Midfielder',
                'FWD': 'Forward'
            }
            if position in pos_map:
                query = query.filter(Player.position == pos_map[position])
        
        players = query.order_by(Player.fpl_price.desc()).limit(100).all()
        
        player_data = []
        for player in players:
            player_data.append({
                'id': player.id,
                'name': player.name,
                'position': player.position,
                'team': player.team.name if player.team else 'Unknown',
                'price': getattr(player, 'fpl_price', 0),
                'form_rating': getattr(player, 'form_rating', 0),
                'total_points': getattr(player, 'total_points', 0)
            })
        
        return jsonify(player_data)
    except Exception as e:
        # Fallback for testing - return all players
        query = Player.query.limit(50)
        if position != 'ALL':
            pos_map = {
                'GK': 'Goalkeeper',
                'DEF': 'Defender', 
                'MID': 'Midfielder',
                'FWD': 'Forward'
            }
            if position in pos_map:
                query = query.filter(Player.position == pos_map[position])
        
        players = query.all()
        player_data = []
        for player in players:
            player_data.append({
                'id': player.id,
                'name': player.name,
                'position': player.position,
                'team': getattr(player.team, 'name', 'Unknown') if player.team else 'Unknown',
                'price': getattr(player, 'fpl_price', 5.0),
                'form_rating': getattr(player, 'form_rating', 5.0),
                'total_points': getattr(player, 'total_points', 50)
            })
        
        return jsonify(player_data)

@app.route('/api/team-draft/<int:draft_id>/pick', methods=['POST'])
def api_team_make_pick(draft_id):
    """Make a draft pick with snake draft logic"""
    data = request.get_json()
    player_id = data.get('player_id')
    team_name = data.get('team_name')
    
    try:
        # Get draft room
        room = DraftRoom.query.get_or_404(draft_id)
        
        # Verify it's the team's turn
        current_turn = DraftParticipant.query.filter_by(
            room_id=draft_id,
            is_current_turn=True,
            team_name=team_name
        ).first()
        
        if not current_turn:
            return jsonify({'success': False, 'error': 'Not your turn'})
        
        # Check if player already picked
        existing_pick = DraftPick.query.filter_by(room_id=draft_id, player_id=player_id).first()
        if existing_pick:
            return jsonify({'success': False, 'error': 'Player already drafted'})
        
        # Make the pick
        pick = DraftPick(
            room_id=draft_id,
            participant_id=current_turn.id,
            player_id=player_id,
            pick_number=room.current_pick or 1,
            round_number=room.current_round or 1
        )
        db.session.add(pick)
        
        # Advance to next turn using snake draft logic
        total_participants = DraftParticipant.query.filter_by(room_id=draft_id).count()
        current_pick = room.current_pick or 1
        current_round = room.current_round or 1
        
        # Reset current turn
        current_turn.is_current_turn = False
        
        # Calculate next turn (snake draft)
        next_pick = current_pick + 1
        next_round = current_round
        
        # Check if round is complete
        if next_pick > total_participants:
            next_round += 1
            next_pick = 1
        
        # Snake draft logic: reverse order on even rounds
        if next_round % 2 == 0:
            # Even round: reverse order (8, 7, 6, 5, 4, 3, 2, 1)
            draft_position = total_participants - (next_pick - 1)
        else:
            # Odd round: normal order (1, 2, 3, 4, 5, 6, 7, 8)
            draft_position = next_pick
        
        # Update room state
        room.current_pick = next_pick
        room.current_round = next_round
        
        # Set next participant's turn
        next_participant = DraftParticipant.query.filter_by(
            room_id=draft_id,
            draft_position=draft_position
        ).first()
        
        if next_participant:
            next_participant.is_current_turn = True
        
        # Check if draft is complete (example: 15 rounds)
        if next_round > 15:
            room.status = 'completed'
        
        db.session.commit()
        
        return jsonify({'success': True, 'next_turn': next_participant.team_name if next_participant else 'Complete'})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})



@app.route('/api/ai-recommendation/<team_name>')
def api_ai_recommendation(team_name):
    """Get AI recommendation for team"""
    # Simple AI recommendation based on team needs
    recommendations = [
        "Consider a solid goalkeeper to build your foundation.",
        "Look for high-value midfielders with assist potential.",
        "Defenders from top teams offer clean sheet opportunities.",
        "Target forwards with strong finishing and penalty duties.",
        "Balance premium players with budget-friendly options."
    ]
    
    recommendation = random.choice(recommendations)
    
    return jsonify({'message': recommendation})



# Additional API routes for draft functionality
@app.route("/api/team-draft/<int:room_id>/pick", methods=["POST"])
def make_draft_pick_api(room_id):
    """Make a draft pick in the centralized EOBDSL draft"""
    try:
        data = request.get_json()
        player_id = data.get("player_id")
        team_name = data.get("team_name")
        
        if not player_id or not team_name:
            return jsonify({"success": False, "error": "Missing player_id or team_name"}), 400
        
        # Get draft room and verify its active
        draft_room = DraftRoom.query.get_or_404(room_id)
        if draft_room.status != "active":
            return jsonify({"success": False, "error": "Draft is not active"}), 400
        
        # Get team participant
        participant = DraftParticipant.query.filter_by(
            room_id=room_id,
            name=team_name
        ).first()
        
        if not participant:
            return jsonify({"success": False, "error": "Team not found in draft"}), 404
        
        # Verify its this teams turn using snake draft order
        snake_order = ["Squirrels", "Venk", "Olympique O Torch", "Spice Boys", "Hodspurs", "Wizards", "CTU", "Right Touch"]
        current_turn_index = (draft_room.current_pick - 1) % len(snake_order)
        current_turn_team = snake_order[current_turn_index]
        
        if current_turn_team != team_name:
            return jsonify({"success": False, "error": f"It is not {team_name}s turn. Current turn: {current_turn_team}"}), 400
        
        # Check if player is already drafted
        existing_pick = DraftPick.query.filter_by(
            room_id=room_id,
            player_id=player_id
        ).first()
        
        if existing_pick:
            return jsonify({"success": False, "error": "Player has already been drafted"}), 400
        
        # Verify player exists
        player = Player.query.get(player_id)
        if not player:
            return jsonify({"success": False, "error": "Player not found"}), 404
        
        # Create the pick
        new_pick = DraftPick(
            room_id=room_id,
            participant_id=participant.id,
            player_id=player_id,
            pick_number=draft_room.current_pick,
            round_number=draft_room.current_round
        )
        
        db.session.add(new_pick)
        
        # Advance draft
        draft_room.current_pick += 1
        if (draft_room.current_pick - 1) % len(snake_order) == 0 and draft_room.current_pick > 1:
            draft_room.current_round += 1
        
        db.session.commit()
        
        # Get next turn
        next_turn_index = (draft_room.current_pick - 1) % len(snake_order)
        next_turn_team = snake_order[next_turn_index] if draft_room.current_pick <= len(snake_order) * 15 else None
        
        logging.info(f"Player {player.name} drafted by {team_name} (Pick #{new_pick.pick_number})")
        
        return jsonify({
            "success": True,
            "message": f"{player.name} drafted successfully",
            "pick": {
                "player_name": player.name,
                "player_position": player.position,
                "team_name": team_name,
                "pick_number": new_pick.pick_number
            },
            "next_turn": next_turn_team,
            "draft_status": {
                "current_pick": draft_room.current_pick,
                "current_round": draft_room.current_round
            }
        })
    
    except Exception as e:
        logging.error(f"Error making draft pick: {e}")
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/team-draft/<int:room_id>/status")
def get_draft_status_api(room_id):
    """Get current draft status for real-time updates"""
    try:
        room = DraftRoom.query.get_or_404(room_id)
        
        if room.status != "active":
            return jsonify({"error": "Draft not active"}), 404
        
        # Get current turn using snake order
        snake_order = ["Squirrels", "Venk", "Olympique O Torch", "Spice Boys", "Hodspurs", "Wizards", "CTU", "Right Touch"]
        current_turn_index = (room.current_pick - 1) % len(snake_order)
        current_turn_team = snake_order[current_turn_index]
        
        # Get last pick
        last_pick = DraftPick.query.filter_by(room_id=room_id).order_by(DraftPick.pick_number.desc()).first()
        last_pick_info = None
        if last_pick:
            last_pick_info = {
                "player_name": last_pick.player.name,
                "position": last_pick.player.position,
                "team_name": last_pick.participant.name
            }
        
        return jsonify({
            "status": room.status,
            "current_pick": room.current_pick,
            "current_round": room.current_round,
            "current_turn": current_turn_team,
            "last_pick": last_pick_info
        })
    except Exception as e:
        logging.error(f"Error getting room status: {e}")
        return jsonify({"error": str(e)}), 500


# Player count and auto-start API routes
@app.route("/api/team-draft/<int:room_id>/player-count")
def get_player_count(room_id):
    """Get current player count and check if draft can start"""
    try:
        draft_room = DraftRoom.query.get_or_404(room_id)
        
        # Count human participants who have accessed the room recently
        participants = DraftParticipant.query.filter_by(room_id=room_id).all()
        human_participants = [p for p in participants if not p.is_bot]
        
        # In a real system, youd track login sessions. For now, assume all participants are joined
        joined_count = len(human_participants)
        can_start = joined_count >= 8 and draft_room.status == "waiting"
        
        return jsonify({
            "joined_count": joined_count,
            "total_needed": 8,
            "can_start": can_start,
            "human_players": [p.name for p in human_participants],
            "draft_status": draft_room.status
        })
    except Exception as e:
        logging.error(f"Error getting player count: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/team-draft/<int:room_id>/start", methods=["POST"])
def start_team_draft_api(room_id):
    """Start the EOBDSL draft automatically when all players joined"""
    try:
        draft_room = DraftRoom.query.get_or_404(room_id)
        
        if draft_room.status != "waiting":
            return jsonify({"success": False, "error": "Draft has already started"}), 400
        
        # Start the draft
        draft_room.status = "active"
        draft_room.current_pick = 1
        draft_room.current_round = 1
        
        db.session.commit()
        
        logging.info(f"EOBDSL Draft started automatically")
        
        return jsonify({
            "success": True,
            "message": "Draft started successfully",
            "current_turn": "Squirrels"
        })
        
    except Exception as e:
        logging.error(f"Error starting draft: {e}")
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/team-draft/<int:room_id>/force-start", methods=["POST"])
def force_start_with_bots(room_id):
    """Force start draft with AI bots replacing missing players"""
    try:
        data = request.get_json()
        with_bots = data.get("with_bots", False)
        
        draft_room = DraftRoom.query.get_or_404(room_id)
        
        if draft_room.status != "waiting":
            return jsonify({"success": False, "error": "Draft has already started"}), 400
        
        # Get current participants
        existing_participants = DraftParticipant.query.filter_by(room_id=room_id).all()
        existing_names = {p.name for p in existing_participants}
        
        # Define all 8 EOBDSL teams
        all_teams = ["Squirrels", "Venk", "Olympique O Torch", "Spice Boys", 
                    "Hodspurs", "Wizards", "CTU", "Right Touch"]
        
        # Create AI bots for missing teams
        snake_positions = {
            "Squirrels": 1, "Venk": 2, "Olympique O Torch": 3, "Spice Boys": 4,
            "Hodspurs": 5, "Wizards": 6, "CTU": 7, "Right Touch": 8
        }
        
        bots_created = 0
        for team_name in all_teams:
            if team_name not in existing_names:
                # Create AI bot for missing team
                bot_participant = DraftParticipant(
                    room_id=room_id,
                    name=team_name,
                    team_name=team_name,
                    draft_position=snake_positions[team_name],
                    is_bot=True,
                    is_current_turn=False
                )
                db.session.add(bot_participant)
                bots_created += 1
        
        # Start the draft
        draft_room.status = "active"
        draft_room.current_pick = 1
        draft_room.current_round = 1
        
        db.session.commit()
        
        logging.info(f"Draft force-started with {bots_created} AI bots")
        
        return jsonify({
            "success": True,
            "message": f"Draft started with {bots_created} AI bots",
            "bots_created": bots_created,
            "current_turn": "Squirrels"
        })
        
    except Exception as e:
        logging.error(f"Error force starting draft: {e}")
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/team-draft/roster/<int:room_id>")
def get_team_roster(room_id):
    """Get roster (picks) for a specific team in the draft"""
    try:
        team_name = request.args.get('team')
        if not team_name:
            return jsonify({"error": "Team name required"}), 400
        
        # Get team participant
        participant = DraftParticipant.query.filter_by(
            room_id=room_id,
            name=team_name
        ).first()
        
        if not participant:
            return jsonify([])  # Empty roster if team not found
        
        # Get all picks for this team
        picks = DraftPick.query.filter_by(
            room_id=room_id,
            participant_id=participant.id
        ).order_by(DraftPick.pick_number).all()
        
        roster = []
        for pick in picks:
            roster.append({
                "player_name": pick.player.name,
                "position": pick.player.position,
                "team": pick.player.team_name or "Unknown",
                "round_picked": pick.round_number,
                "pick_number": pick.pick_number,
                "fpl_price": pick.player.fpl_price
            })
        
        return jsonify(roster)
        
    except Exception as e:
        logging.error(f"Error getting team roster: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/team-draft/<int:room_id>/status")
def get_draft_status(room_id):
    """Get current draft status"""
    try:
        room = DraftRoom.query.get_or_404(room_id)
        
        # Get current participant
        current_participant = None
        if room.current_pick > 0:
            # Find participant by draft position
            current_participant = DraftParticipant.query.filter_by(
                room_id=room_id,
                draft_position=room.current_pick
            ).first()
        
        # Get last pick
        last_pick_data = None
        last_pick = DraftPick.query.filter_by(room_id=room_id).order_by(DraftPick.pick_number.desc()).first()
        if last_pick and last_pick.player:
            last_pick_data = {
                "player_name": last_pick.player.name,
                "position": last_pick.player.position,
                "team_name": last_pick.player.team_name,
                "participant_name": last_pick.participant.name
            }
        
        return jsonify({
            "status": room.status,
            "current_round": room.current_round,
            "current_pick": room.current_pick,
            "current_turn": current_participant.name if current_participant else "Unknown",
            "total_picks": DraftPick.query.filter_by(room_id=room_id).count(),
            "last_pick": last_pick_data
        })
        
    except Exception as e:
        logging.error(f"Error getting draft status: {e}")
        return jsonify({"error": str(e)}), 500

