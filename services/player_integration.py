"""
Player Integration Service
Integrates FPL scraper with database models and applies league coefficients
"""

from typing import List, Dict, Optional
from sqlalchemy.exc import IntegrityError
from app import db
from models import Player, Team, LeagueCoefficient
from services.fpl_scraper import FPLDataScraper, FPLPlayer, FPLTeam
import logging


class PlayerIntegrationService:
    """Handles integration of FPL data with database"""
    
    def __init__(self):
        self.scraper = FPLDataScraper()
        self.logger = logging.getLogger(__name__)
    
    def sync_teams_from_fpl(self, fpl_teams: List[FPLTeam]) -> Dict[int, int]:
        """Sync FPL teams to database, returns mapping of FPL team ID to DB team ID"""
        team_mapping = {}
        
        for fpl_team in fpl_teams:
            # Check if team already exists
            existing_team = Team.query.filter_by(name=fpl_team.name).first()
            
            if existing_team:
                # Update existing team
                existing_team.short_name = fpl_team.short_name
                existing_team.strength_overall = (fpl_team.strength_overall_home + fpl_team.strength_overall_away) / 2
                existing_team.strength_attack = (fpl_team.strength_attack_home + fpl_team.strength_attack_away) / 2
                existing_team.strength_defence = (fpl_team.strength_defence_home + fpl_team.strength_defence_away) / 2
                team_mapping[fpl_team.id] = existing_team.id
            else:
                # Create new team
                new_team = Team(
                    name=fpl_team.name,
                    short_name=fpl_team.short_name,
                    league='Premier League',
                    strength_overall=(fpl_team.strength_overall_home + fpl_team.strength_overall_away) / 2,
                    strength_attack=(fpl_team.strength_attack_home + fpl_team.strength_attack_away) / 2,
                    strength_defence=(fpl_team.strength_defence_home + fpl_team.strength_defence_away) / 2
                )
                
                try:
                    db.session.add(new_team)
                    db.session.flush()  # Get the ID
                    team_mapping[fpl_team.id] = new_team.id
                    self.logger.info(f"Created new team: {new_team.name}")
                except IntegrityError as e:
                    db.session.rollback()
                    self.logger.error(f"Error creating team {fpl_team.name}: {e}")
                    continue
        
        db.session.commit()
        return team_mapping
    
    def calculate_adjusted_value(self, fpl_player: FPLPlayer, league_coefficient: float = 1.0) -> float:
        """Calculate player value adjusted for league strength and new defensive rules"""
        base_value = fpl_player.price
        
        # Adjust for form and performance
        form_multiplier = max(0.8, min(1.2, fpl_player.form / 5.0)) if fpl_player.form > 0 else 1.0
        
        # Points per game adjustment
        ppg_multiplier = max(0.9, min(1.3, fpl_player.points_per_game / 6.0)) if fpl_player.points_per_game > 0 else 1.0
        
        # New defensive contribution bonus for defenders
        defensive_bonus = 0
        if fpl_player.position == 'DEF' and fpl_player.potential_defensive_points > 0:
            # Defenders with good defensive stats get 5-15% value boost
            defensive_bonus = min(0.15, fpl_player.potential_defensive_points / 40.0)
        elif fpl_player.position in ['MID', 'FWD'] and fpl_player.potential_defensive_points > 0:
            # Midfielders/forwards with defensive contributions get smaller boost
            defensive_bonus = min(0.08, fpl_player.potential_defensive_points / 60.0)
        
        # Apply all multipliers
        adjusted_value = base_value * league_coefficient * form_multiplier * ppg_multiplier * (1 + defensive_bonus)
        
        return round(adjusted_value, 1)
    
    def sync_players_from_fpl(self, fpl_players: List[FPLPlayer], team_mapping: Dict[int, int]) -> int:
        """Sync FPL players to database with new defensive rules applied"""
        players_created = 0
        players_updated = 0
        
        # Get Premier League coefficient
        prem_league = LeagueCoefficient.query.filter_by(league_name='Premier League').first()
        league_coeff = prem_league.coefficient if prem_league else 1.0
        
        for fpl_player in fpl_players:
            # Find team ID from mapping
            team_id = None
            for fpl_team_id, db_team_id in team_mapping.items():
                fpl_team = next((t for t in self.scraper.teams_data.values() if t.id == fpl_team_id), None)
                if fpl_team and fpl_team.short_name == fpl_player.team:
                    team_id = db_team_id
                    break
            
            if not team_id:
                self.logger.warning(f"Could not find team for player {fpl_player.web_name}")
                continue
            
            # Check if player exists
            existing_player = Player.query.filter_by(
                name=f"{fpl_player.first_name} {fpl_player.second_name}".strip(),
                team_id=team_id
            ).first()
            
            # Calculate adjusted market value with new defensive rules
            adjusted_value = self.calculate_adjusted_value(fpl_player, league_coeff)
            
            if existing_player:
                # Update existing player with latest FPL data
                existing_player.position = fpl_player.position
                existing_player.market_value = adjusted_value
                existing_player.fpl_price = fpl_player.price
                existing_player.total_points = fpl_player.total_points
                existing_player.points_per_game = fpl_player.points_per_game
                existing_player.selected_by_percent = fpl_player.selected_by_percent
                existing_player.form = fpl_player.form
                existing_player.goals_scored = fpl_player.goals_scored
                existing_player.assists = fpl_player.assists
                existing_player.clean_sheets = fpl_player.clean_sheets
                existing_player.goals_conceded = fpl_player.goals_conceded
                existing_player.yellow_cards = fpl_player.yellow_cards
                existing_player.red_cards = fpl_player.red_cards
                existing_player.saves = fpl_player.saves
                existing_player.bonus_points = fpl_player.bonus
                existing_player.ict_index = fpl_player.ict_index
                existing_player.expected_goals = fpl_player.expected_goals
                existing_player.expected_assists = fpl_player.expected_assists
                existing_player.expected_goals_conceded = fpl_player.expected_goals_conceded
                # New defensive stats
                existing_player.potential_defensive_points = fpl_player.potential_defensive_points
                existing_player.fpl_id = fpl_player.id
                
                players_updated += 1
            else:
                # Create new player
                new_player = Player(
                    name=f"{fpl_player.first_name} {fpl_player.second_name}".strip(),
                    position=fpl_player.position,
                    team_id=team_id,
                    market_value=adjusted_value,
                    fpl_price=fpl_player.price,
                    fpl_id=fpl_player.id,
                    total_points=fpl_player.total_points,
                    points_per_game=fpl_player.points_per_game,
                    selected_by_percent=fpl_player.selected_by_percent,
                    form=fpl_player.form,
                    goals_scored=fpl_player.goals_scored,
                    assists=fpl_player.assists,
                    clean_sheets=fpl_player.clean_sheets,
                    goals_conceded=fpl_player.goals_conceded,
                    yellow_cards=fpl_player.yellow_cards,
                    red_cards=fpl_player.red_cards,
                    saves=fpl_player.saves,
                    bonus_points=fpl_player.bonus,
                    ict_index=fpl_player.ict_index,
                    expected_goals=fpl_player.expected_goals,
                    expected_assists=fpl_player.expected_assists,
                    expected_goals_conceded=fpl_player.expected_goals_conceded,
                    potential_defensive_points=fpl_player.potential_defensive_points
                )
                
                try:
                    db.session.add(new_player)
                    players_created += 1
                except IntegrityError as e:
                    db.session.rollback()
                    self.logger.error(f"Error creating player {new_player.name}: {e}")
                    continue
        
        db.session.commit()
        self.logger.info(f"Player sync complete: {players_created} created, {players_updated} updated")
        return players_created + players_updated
    
    def perform_full_sync(self) -> Dict[str, int]:
        """Perform complete sync of FPL data to database"""
        self.logger.info("Starting full FPL data sync...")
        
        # Get all FPL data
        fpl_data = self.scraper.get_all_fpl_data()
        
        if not fpl_data:
            self.logger.error("Failed to fetch FPL data")
            return {"error": 1}
        
        # Sync teams first
        team_mapping = self.sync_teams_from_fpl(fpl_data['teams'])
        self.logger.info(f"Synced {len(team_mapping)} teams")
        
        # Sync players
        players_synced = self.sync_players_from_fpl(fpl_data['players'], team_mapping)
        
        # Analyze defensive rule impact
        defensive_analysis = self.analyze_defensive_impact(fpl_data['players'])
        
        result = {
            "teams_synced": len(team_mapping),
            "players_synced": players_synced,
            "total_fpl_players": fpl_data['total_players'],
            "defensive_rules_applied": True,
            "season": fpl_data['season'],
            "defensive_analysis": defensive_analysis
        }
        
        self.logger.info(f"Full sync complete: {result}")
        return result
    
    def analyze_defensive_impact(self, fpl_players: List[FPLPlayer]) -> Dict:
        """Analyze impact of new defensive contribution rules"""
        position_stats = {}
        
        for position in ['GK', 'DEF', 'MID', 'FWD']:
            pos_players = [p for p in fpl_players if p.position == position]
            if not pos_players:
                continue
            
            total_defensive_points = sum(p.potential_defensive_points for p in pos_players)
            avg_defensive_points = total_defensive_points / len(pos_players) if pos_players else 0
            
            # Find top performers
            top_defensive = sorted(pos_players, key=lambda x: x.potential_defensive_points, reverse=True)[:5]
            
            position_stats[position] = {
                "player_count": len(pos_players),
                "total_defensive_points": total_defensive_points,
                "avg_defensive_points": round(avg_defensive_points, 2),
                "top_defensive_performers": [
                    {
                        "name": p.web_name,
                        "team": p.team,
                        "defensive_points": p.potential_defensive_points,
                        "price": p.price
                    } for p in top_defensive if p.potential_defensive_points > 0
                ]
            }
        
        return position_stats
    
    def get_defensive_value_picks(self, max_price: float = 6.0) -> List[Dict]:
        """Get best value defensive picks under new rules"""
        defensive_players = Player.query.filter(
            Player.position.in_(['DEF', 'MID']),
            Player.fpl_price <= max_price,
            Player.potential_defensive_points > 0
        ).order_by(Player.potential_defensive_points.desc()).limit(20).all()
        
        value_picks = []
        for player in defensive_players:
            value_ratio = player.potential_defensive_points / player.fpl_price if player.fpl_price > 0 else 0
            value_picks.append({
                "name": player.name,
                "team": player.team.name if player.team else "",
                "position": player.position,
                "price": player.fpl_price,
                "defensive_points": player.potential_defensive_points,
                "value_ratio": round(value_ratio, 2),
                "total_points": player.total_points
            })
        
        return sorted(value_picks, key=lambda x: x['value_ratio'], reverse=True)


def sync_fpl_data():
    """Standalone function to sync FPL data"""
    service = PlayerIntegrationService()
    return service.perform_full_sync()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = sync_fpl_data()
    print(f"Sync result: {result}")