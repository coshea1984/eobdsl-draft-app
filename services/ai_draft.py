import json
import random
import logging
from models import Player, DraftPick, DraftParticipant

class AIManager:
    def __init__(self):
        self.load_bot_personalities()
    
    def load_bot_personalities(self):
        """Load AI bot personality configurations"""
        try:
            with open('data/bot_personalities.json', 'r') as f:
                self.personalities = json.load(f)
        except Exception as e:
            logging.error(f"Error loading bot personalities: {e}")
            # Fallback personalities
            self.personalities = {
                "aggressive": {
                    "name": "Aggressive Manager",
                    "description": "Targets high-value attacking players",
                    "position_preferences": {"FWD": 0.4, "MID": 0.3, "DEF": 0.2, "GK": 0.1},
                    "value_threshold": 25.0,
                    "risk_tolerance": 0.8
                },
                "conservative": {
                    "name": "Conservative Manager", 
                    "description": "Focuses on solid defensive foundation",
                    "position_preferences": {"DEF": 0.4, "GK": 0.2, "MID": 0.3, "FWD": 0.1},
                    "value_threshold": 15.0,
                    "risk_tolerance": 0.3
                },
                "balanced": {
                    "name": "Balanced Manager",
                    "description": "Well-rounded team building approach",
                    "position_preferences": {"FWD": 0.25, "MID": 0.3, "DEF": 0.3, "GK": 0.15},
                    "value_threshold": 20.0,
                    "risk_tolerance": 0.5
                },
                "position_focused": {
                    "name": "Position-Focused Manager",
                    "description": "Fills positions systematically",
                    "position_preferences": {"GK": 0.2, "DEF": 0.3, "MID": 0.3, "FWD": 0.2},
                    "value_threshold": 18.0,
                    "risk_tolerance": 0.4
                }
            }
    
    def make_ai_pick(self, participant, available_players, team_needs):
        """Make an AI draft pick based on bot personality"""
        try:
            personality = self.personalities.get(participant.bot_personality, self.personalities['balanced'])
            
            # Filter players based on position needs and personality
            candidate_players = self.filter_candidates(
                available_players, 
                team_needs, 
                personality,
                participant.budget_remaining
            )
            
            if not candidate_players:
                # Fallback to any available player
                candidate_players = available_players[:10]
            
            # Score and select best player
            best_player = self.score_players(candidate_players, personality, team_needs)
            
            return best_player
            
        except Exception as e:
            logging.error(f"Error making AI pick: {e}")
            return random.choice(available_players) if available_players else None
    
    def filter_candidates(self, available_players, team_needs, personality, budget):
        """Filter potential picks based on team needs and personality"""
        candidates = []
        
        # Position preferences from personality
        position_prefs = personality['position_preferences']
        value_threshold = personality['value_threshold']
        
        for player in available_players:
            # Check budget
            if player.market_value > budget:
                continue
            
            # Check value threshold
            if player.adjusted_rating < value_threshold:
                continue
            
            # Position preference scoring
            position_score = position_prefs.get(player.position, 0.1)
            
            # Team needs bonus
            needs_bonus = 1.0
            if player.position in team_needs['priority_positions']:
                needs_bonus = 1.5
            elif player.position in team_needs['filled_positions']:
                needs_bonus = 0.5
            
            # Add to candidates with scoring
            candidates.append({
                'player': player,
                'base_score': player.adjusted_rating,
                'position_score': position_score,
                'needs_bonus': needs_bonus
            })
        
        # Sort by combined score
        candidates.sort(key=lambda x: x['base_score'] * x['position_score'] * x['needs_bonus'], reverse=True)
        
        # Return top candidates
        return [c['player'] for c in candidates[:20]]
    
    def score_players(self, players, personality, team_needs):
        """Score players and return the best choice"""
        if not players:
            return None
        
        best_player = None
        best_score = 0
        
        risk_tolerance = personality['risk_tolerance']
        
        for player in players:
            score = 0
            
            # Base rating
            score += player.adjusted_rating
            
            # Position need multiplier
            if player.position in team_needs['priority_positions']:
                score *= 1.5
            elif player.position in team_needs['filled_positions']:
                score *= 0.7
            
            # Risk adjustment
            if player.injury_status != 'Available':
                score *= (1 - risk_tolerance)
            
            # Form bonus (using FPL form rating)
            if hasattr(player, 'form') and player.form and player.form > 0:
                score += player.form * 2
            
            # Defensive points bonus for 2025/26 rules
            if hasattr(player, 'potential_defensive_points') and player.potential_defensive_points:
                score += player.potential_defensive_points
            
            if score > best_score:
                best_score = score
                best_player = player
        
        return best_player
    
    def analyze_team_needs(self, participant_picks):
        """Analyze what positions the team needs"""
        position_counts = {'GK': 0, 'DEF': 0, 'MID': 0, 'FWD': 0}
        
        for pick in participant_picks:
            position = pick.player.position
            position_counts[position] += 1
        
        # Determine priority positions (most needed)
        priority_positions = []
        filled_positions = []
        
        # Standard formation requirements
        requirements = {'GK': 1, 'DEF': 4, 'MID': 4, 'FWD': 2}
        
        for position, current_count in position_counts.items():
            required = requirements[position]
            if current_count < required:
                priority_positions.append(position)
            elif current_count >= required:
                filled_positions.append(position)
        
        return {
            'position_counts': position_counts,
            'priority_positions': priority_positions,
            'filled_positions': filled_positions,
            'total_players': sum(position_counts.values())
        }
    
    def get_personality_description(self, personality_type):
        """Get description of AI personality"""
        personality = self.personalities.get(personality_type, {})
        return personality.get('description', 'Standard AI manager')
