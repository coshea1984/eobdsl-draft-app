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
        """Make an AI draft pick based on bot personality and comprehensive data analysis"""
        try:
            personality = self.personalities.get(participant.bot_personality, self.personalities['balanced'])
            
            # Sort available players by FPL value first (highest to lowest)
            available_players = sorted(available_players, key=lambda x: getattr(x, 'fpl_price', 0), reverse=True)
            
            # Filter players based on position needs, personality, and budget
            candidate_players = self.filter_candidates(
                available_players, 
                team_needs, 
                personality,
                participant.budget_remaining
            )
            
            if not candidate_players:
                # Fallback: get affordable players from top FPL values
                candidate_players = [p for p in available_players if p.price <= participant.budget_remaining][:15]
            
            if not candidate_players:
                # Last resort: cheapest available player
                candidate_players = sorted(available_players, key=lambda x: x.price)[:5]
            
            # Score and select best player using comprehensive analysis
            best_player = self.score_players_comprehensive(candidate_players, personality, team_needs, participant)
            
            return best_player
            
        except Exception as e:
            logging.error(f"Error making AI pick: {e}")
            return available_players[0] if available_players else None
    
    def score_players_comprehensive(self, players, personality, team_needs, participant):
        """Score players using comprehensive data including FPL value, xG, injury history"""
        if not players:
            return None
            
        scored_players = []
        
        for player in players:
            score = 0
            
            # 1. FPL Value Score (30% weight) - Higher price = better player generally
            fpl_price = getattr(player, 'fpl_price', 0)
            fpl_score = min(fpl_price / 15.0, 1.0) * 30
            
            # 2. Position Need Score (25% weight)
            position_need = team_needs.get(player.position, 0)
            position_pref = personality['position_preferences'].get(player.position, 0.1)
            position_score = (position_need * 0.6 + position_pref * 0.4) * 25
            
            # 3. Performance Score (20% weight) - Based on goals, assists, points
            performance_score = 0
            if hasattr(player, 'total_points') and player.total_points:
                performance_score = min(player.total_points / 200.0, 1.0) * 20
            elif hasattr(player, 'goals_scored') and player.goals_scored:
                # Estimate performance from goals/assists
                goals = getattr(player, 'goals_scored', 0)
                assists = getattr(player, 'assists', 0)
                estimated_points = (goals * 5) + (assists * 3) + 50  # Rough estimate
                performance_score = min(estimated_points / 200.0, 1.0) * 20
            
            # 4. Value for Money Score (15% weight) - Performance per £M
            vfm_score = 0
            if fpl_price > 0 and hasattr(player, 'total_points') and player.total_points:
                value_ratio = player.total_points / fpl_price
                vfm_score = min(value_ratio / 20.0, 1.0) * 15
            
            # 5. Injury Risk Penalty (10% weight) - Lower score for injury-prone players
            injury_penalty = 0
            if hasattr(player, 'injury_history'):
                # Penalize players with many injuries or long injury periods
                total_injuries = getattr(player.injury_history, 'total_injuries', 0)
                total_days = getattr(player.injury_history, 'total_days_missed', 0)
                if total_injuries > 10 or total_days > 300:
                    injury_penalty = -10  # Significant penalty
                elif total_injuries > 5 or total_days > 150:
                    injury_penalty = -5   # Moderate penalty
            
            # Total score
            total_score = fpl_score + position_score + performance_score + vfm_score + injury_penalty
            
            # Apply personality risk tolerance
            risk_factor = personality.get('risk_tolerance', 0.5)
            if fpl_price > personality.get('value_threshold', 20.0):
                if risk_factor > 0.7:
                    total_score *= 1.1  # Bonus for high-risk personalities
                elif risk_factor < 0.4:
                    total_score *= 0.9  # Penalty for conservative personalities
            
            scored_players.append((player, total_score))
            
        # Sort by score and return best player
        scored_players.sort(key=lambda x: x[1], reverse=True)
        
        logging.info(f"🤖 AI {participant.manager_name} analyzing {len(scored_players)} players")
        if scored_players:
            best_player, best_score = scored_players[0]
            player_price = getattr(best_player, 'fpl_price', 0)
            logging.info(f"🎯 Best choice: {best_player.name} (£{player_price}M) - Score: {best_score:.1f}")
            return best_player
        
        return None
    
    def filter_candidates(self, available_players, team_needs, personality, budget):
        """Filter available players based on needs, personality, and budget constraints"""
        candidates = []
        
        # Prioritize positions we need most
        urgent_positions = [pos for pos, need in team_needs.items() if need > 0]
        
        for player in available_players:
            # Check budget constraint (must be affordable)
            player_price = getattr(player, 'fpl_price', 0)
            if player_price > budget:
                continue
                
            # Priority boost for needed positions
            if player.position in urgent_positions:
                candidates.append(player)
                continue
                
            # Check position preference from personality
            position_pref = personality['position_preferences'].get(player.position, 0)
            if position_pref >= 0.1:  # Accept if personality likes this position
                candidates.append(player)
                
            # Don't exclude too harshly - AI should consider good value players
            if getattr(player, 'fpl_price', 0) >= 4.0:  # Minimum quality threshold
                candidates.append(player)
                
        # Sort by FPL value (better players first) and limit results
        candidates = sorted(set(candidates), key=lambda x: getattr(x, 'fpl_price', 0), reverse=True)
        return candidates[:25]  # Reasonable candidate pool
    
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
