from flask import render_template, request, jsonify, session, redirect, url_for, flash
from app import app, db
from models import DraftRoom, DraftParticipant, Player, DraftPick, ManagerReputation, LeagueCoefficient
from services.football_api import FootballAPIService
from services.ai_draft import AIManager
from services.draft_engine import DraftEngine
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
        
        pick = DraftPick(
            room_id=room_id,
            participant_id=participant.id,
            player_id=player_id,
            pick_number=pick_number,
            round_number=room.current_round
        )
        db.session.add(pick)
        
        # Update room state
        draft_engine.advance_pick(room_id)
        
        db.session.commit()
        
        # Process next turn (AI picks)
        draft_engine.process_turn(room_id)
        
        return jsonify({'success': True})
        
    except Exception as e:
        logging.error(f"Error making pick: {e}")
        return jsonify({'success': False, 'error': str(e)})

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
    """Player search and analysis"""
    # Get search parameters
    position = request.args.get('position', '')
    team = request.args.get('team', '')
    league = request.args.get('league', '')
    min_value = request.args.get('min_value', 0, type=float)
    max_value = request.args.get('max_value', 100, type=float)
    
    # Build query
    query = Player.query
    
    if position:
        query = query.filter(Player.position == position)
    if team:
        query = query.filter(Player.team.contains(team))
    if league:
        query = query.filter(Player.league == league)
    if min_value:
        query = query.filter(Player.market_value >= min_value)
    if max_value:
        query = query.filter(Player.market_value <= max_value)
    
    players = query.order_by(Player.adjusted_rating.desc()).limit(100).all()
    
    # Get unique values for filters
    positions = db.session.query(Player.position).distinct().all()
    teams = db.session.query(Player.team).distinct().limit(50).all()
    leagues = db.session.query(Player.league).distinct().all()
    
    return render_template('player_search.html', 
                         players=players,
                         positions=[p[0] for p in positions],
                         teams=[t[0] for t in teams],
                         leagues=[l[0] for l in leagues],
                         filters={
                             'position': position,
                             'team': team,
                             'league': league,
                             'min_value': min_value,
                             'max_value': max_value
                         })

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
