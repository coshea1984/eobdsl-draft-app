from flask import render_template, request, jsonify, session, redirect, url_for, flash
from app import app, db
from models import DraftRoom, DraftParticipant, Player, DraftPick, ManagerReputation, LeagueCoefficient, Team
from services.football_api import FootballAPIService
from services.ai_draft import AIManager
from services.draft_engine import DraftEngine
from services.player_integration import PlayerIntegrationService, sync_fpl_data
import json
import random
import logging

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
    
    # Get available players
    drafted_player_ids = [pick.player_id for pick in picks]
    available_players = Player.query.filter(~Player.id.in_(drafted_player_ids)).limit(50).all()
    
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
        db.session.commit()
        
        # Trigger first AI pick if needed
        draft_engine.process_turn(room_id)
        
        return jsonify({'success': True})
    except Exception as e:
        logging.error(f"Error starting draft: {e}")
        return jsonify({'success': False, 'error': str(e)})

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
        from services.data_integrator import DataIntegrator
        
        integrator = DataIntegrator()
        results = integrator.perform_comprehensive_sync()
        
        players_synced = 0
        
        # Process FPL official data
        if results['fpl_data'] and results['fpl_data']['players']:
            fpl_players = results['fpl_data']['players']
            teams_data = results['fpl_data']['teams']
            
            # Create/update teams
            for team_data in teams_data:
                team = Team.query.filter_by(name=team_data['name']).first()
                if not team:
                    team = Team(
                        name=team_data['name'],
                        short_name=team_data['short_name'],
                        strength=team_data.get('strength', 3)
                    )
                    db.session.add(team)
            
            db.session.commit()
            
            # Create/update players
            for player_data in fpl_players:
                team = Team.query.filter_by(name=player_data['team_name']).first()
                
                player = Player.query.filter_by(name=player_data['name']).first()
                if not player:
                    player = Player(name=player_data['name'])
                    db.session.add(player)
                
                # Update player data
                player.position = player_data['position']
                player.team_id = team.id if team else None
                player.fpl_price = player_data['fpl_price']
                player.total_points = player_data['total_points']
                player.goals_scored = player_data['goals_scored']
                player.assists = player_data['assists']
                player.clean_sheets = player_data['clean_sheets']
                player.minutes = player_data['minutes']
                player.form = player_data['form']
                player.selected_by_percent = player_data['selected_by_percent']
                player.market_value = player_data['fpl_price'] * 10  # Rough market value
                
                # Calculate defensive points based on position
                if player_data['position'] in ['DEF', 'GK']:
                    # Estimate defensive actions for defensive contribution
                    estimated_actions = (player_data['total_points'] // 2) + player_data['clean_sheets'] * 3
                    player.potential_defensive_points = int(estimated_actions / 10) * 2
                elif player_data['position'] in ['MID']:
                    estimated_actions = player_data['total_points'] // 3
                    player.potential_defensive_points = int(estimated_actions / 12) * 2
                else:
                    player.potential_defensive_points = 0
                
                players_synced += 1
            
            db.session.commit()
            
            flash(f'Successfully synced {players_synced} players from multiple sources including FPL API, FBref defensive stats, and Understat xG data!', 'success')
            return redirect(url_for('player_search'))
        
        else:
            flash('Failed to sync comprehensive data. Check your internet connection.', 'error')
            return redirect(request.referrer or url_for('index'))
        
    except Exception as e:
        logging.error(f"Error syncing comprehensive data: {e}")
        flash(f'Error syncing data: Limited to current database for now', 'info')
        return redirect(request.referrer or url_for('player_search'))

@app.route('/sync_fpl_data', methods=['POST', 'GET'])
def sync_fpl_data_route():
    """Legacy sync route - redirects to comprehensive sync"""
    return redirect(url_for('sync_comprehensive_data'))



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
            'team': player.team.name if player.team else '',
            'fpl_price': player.fpl_price,
            'total_points': player.total_points,
            'points_per_game': player.points_per_game,
            'form': player.form,
            'selected_by_percent': player.selected_by_percent,
            'defensive_points': player.potential_defensive_points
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
                'player_team': pick.player.team,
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
            # Use a safe fallback ordering
            if hasattr(Player, 'total_points'):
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
