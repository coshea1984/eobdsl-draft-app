import json
import logging
from app import db
from models import DraftRoom, DraftParticipant, DraftPick, Player
from services.ai_draft import AIManager

class DraftEngine:
    def __init__(self):
        self.ai_manager = AIManager()
    
    def get_current_turn(self, room_id):
        """Get whose turn it is to pick"""
        room = DraftRoom.query.get(room_id)
        if not room:
            return None
        
        # Calculate current pick position based on snake draft
        total_picks = len(DraftPick.query.filter_by(room_id=room_id).all())
        picks_per_round = room.max_participants
        
        current_round = (total_picks // picks_per_round) + 1
        pick_in_round = (total_picks % picks_per_round) + 1
        
        # Snake draft logic
        if current_round % 2 == 1:  # Odd rounds go 1,2,3,4...
            current_position = pick_in_round
        else:  # Even rounds go 4,3,2,1...
            current_position = picks_per_round - pick_in_round + 1
        
        return current_position
    
    def advance_pick(self, room_id):
        """Advance to the next pick"""
        room = DraftRoom.query.get(room_id)
        if not room:
            return False
        
        total_picks = len(DraftPick.query.filter_by(room_id=room_id).all())
        picks_per_round = room.max_participants
        max_rounds = 15  # Standard fantasy draft rounds
        
        # Update current pick and round
        room.current_pick = total_picks + 1
        room.current_round = ((total_picks) // picks_per_round) + 1
        
        # Check if draft is complete
        if total_picks >= (picks_per_round * max_rounds):
            room.status = 'completed'
        
        db.session.commit()
        return True
    
    def process_turn(self, room_id):
        """Process the current turn (handle AI picks)"""
        try:
            room = DraftRoom.query.get(room_id)
            if not room or room.status != 'active':
                return False
            
            current_turn = self.get_current_turn(room_id)
            if not current_turn:
                return False
            
            # Get current participant
            current_participant = DraftParticipant.query.filter_by(
                room_id=room_id, 
                draft_position=current_turn
            ).first()
            
            if not current_participant:
                return False
            
            # If it's an AI participant, make pick automatically with delay
            if current_participant.is_bot:
                import threading
                import time
                from app import app
                
                def delayed_ai_pick():
                    with app.app_context():  # Fix Flask context issue
                        time.sleep(2)  # 2-second delay for realistic pacing
                        self.make_ai_pick(room_id, current_participant)
                        
                        # Continue processing if next turn is also AI
                        next_turn = self.get_current_turn(room_id)
                        if next_turn:
                            next_participant = DraftParticipant.query.filter_by(
                                room_id=room_id,
                                draft_position=next_turn
                            ).first()
                            
                            if next_participant and next_participant.is_bot:
                                # Process next AI pick with delay
                                self.process_turn(room_id)
                
                # Start AI pick in background thread
                thread = threading.Thread(target=delayed_ai_pick)
                thread.daemon = True
                thread.start()
            
            return True
            
        except Exception as e:
            logging.error(f"Error processing turn: {e}")
            return False
    
    def make_ai_pick(self, room_id, participant):
        """Make an AI pick for a bot participant"""
        try:
            # Get available players
            drafted_player_ids = [
                pick.player_id for pick in DraftPick.query.filter_by(room_id=room_id).all()
            ]
            
            available_players = Player.query.filter(
                ~Player.id.in_(drafted_player_ids)
            ).order_by(Player.adjusted_rating.desc()).limit(100).all()
            
            if not available_players:
                logging.warning("No available players for AI pick")
                return False
            
            # Analyze team needs
            participant_picks = DraftPick.query.filter_by(
                room_id=room_id,
                participant_id=participant.id
            ).all()
            
            team_needs = self.ai_manager.analyze_team_needs(participant_picks)
            
            # Let AI choose player
            chosen_player = self.ai_manager.make_ai_pick(
                participant,
                available_players,
                team_needs
            )
            
            if not chosen_player:
                # Fallback to first available
                chosen_player = available_players[0]
            
            # Make the pick
            pick_number = len(DraftPick.query.filter_by(room_id=room_id).all()) + 1
            room = DraftRoom.query.get(room_id)
            
            pick = DraftPick(
                room_id=room_id,
                participant_id=participant.id,
                player_id=chosen_player.id,
                pick_number=pick_number,
                round_number=room.current_round
            )
            
            db.session.add(pick)
            
            # Advance to next pick
            self.advance_pick(room_id)
            
            logging.info(f"🔥 AI {participant.name} picked {chosen_player.name} (£{chosen_player.fpl_price:.1f}M)")
            return True
            
        except Exception as e:
            logging.error(f"Error making AI pick: {e}")
            return False
    
    def analyze_team(self, picks):
        """Analyze a team's composition and strengths"""
        if not picks:
            return {
                'total_players': 0,
                'position_breakdown': {},
                'total_value': 0,
                'average_rating': 0,
                'formation_suggestion': '4-4-2',
                'strengths': [],
                'weaknesses': []
            }
        
        position_counts = {'GK': 0, 'DEF': 0, 'MID': 0, 'FWD': 0}
        total_value = 0
        total_rating = 0
        
        for pick in picks:
            player = pick.player
            position_counts[player.position] += 1
            total_value += player.market_value
            total_rating += player.adjusted_rating
        
        total_players = len(picks)
        average_rating = total_rating / total_players if total_players > 0 else 0
        
        # Analyze strengths and weaknesses
        strengths = []
        weaknesses = []
        
        if position_counts['FWD'] >= 3:
            strengths.append("Strong attacking options")
        elif position_counts['FWD'] < 2:
            weaknesses.append("Lacks attacking depth")
        
        if position_counts['DEF'] >= 5:
            strengths.append("Solid defensive foundation")
        elif position_counts['DEF'] < 4:
            weaknesses.append("Defensive coverage concerns")
        
        if average_rating > 25:
            strengths.append("High quality squad")
        elif average_rating < 15:
            weaknesses.append("Squad quality concerns")
        
        # Formation suggestion
        formation = self.suggest_formation(position_counts)
        
        return {
            'total_players': total_players,
            'position_breakdown': position_counts,
            'total_value': total_value,
            'average_rating': average_rating,
            'formation_suggestion': formation,
            'strengths': strengths,
            'weaknesses': weaknesses
        }
    
    def suggest_formation(self, position_counts):
        """Suggest best formation based on player positions"""
        defenders = position_counts['DEF']
        midfielders = position_counts['MID']
        forwards = position_counts['FWD']
        
        # Common formations
        if defenders >= 4 and midfielders >= 4 and forwards >= 2:
            return "4-4-2"
        elif defenders >= 3 and midfielders >= 5 and forwards >= 2:
            return "3-5-2"
        elif defenders >= 4 and midfielders >= 3 and forwards >= 3:
            return "4-3-3"
        elif defenders >= 5 and midfielders >= 3 and forwards >= 2:
            return "5-3-2"
        else:
            return "4-4-2"  # Default
