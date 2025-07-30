"""
Official Fantasy Premier League Data Scraper
Integrates with FPL API to get real player data and new defensive action rules
"""

import requests
import json
import time
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class FPLPlayer:
    """Represents a Fantasy Premier League player with complete stats"""
    id: int
    web_name: str
    first_name: str
    second_name: str
    team: str
    position: str
    price: float
    total_points: int
    points_per_game: float
    selected_by_percent: float
    form: float
    goals_scored: int
    assists: int
    clean_sheets: int
    goals_conceded: int
    own_goals: int
    penalties_saved: int
    penalties_missed: int
    yellow_cards: int
    red_cards: int
    saves: int
    bonus: int
    bps: int
    influence: float
    creativity: float
    threat: float
    ict_index: float
    starts: int
    expected_goals: float
    expected_assists: float
    expected_goal_involvements: float
    expected_goals_conceded: float
    # New 2025-26 defensive stats
    clearances_blocks_interceptions: int = 0
    tackles: int = 0
    defensive_actions: int = 0  # CBIT for defenders, CBIRT for mids/forwards
    potential_defensive_points: int = 0


@dataclass
class FPLTeam:
    """Represents a Premier League team"""
    id: int
    name: str
    short_name: str
    strength: int
    strength_overall_home: int
    strength_overall_away: int
    strength_attack_home: int
    strength_attack_away: int
    strength_defence_home: int
    strength_defence_away: int


class FPLDataScraper:
    """Scrapes official Fantasy Premier League data and applies new defensive action rules"""
    
    BASE_URL = "https://fantasy.premierleague.com/api"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.teams_data = {}
        self.positions_data = {}
        
    def fetch_bootstrap_data(self) -> Dict:
        """Fetch main bootstrap data from FPL API"""
        try:
            response = self.session.get(f"{self.BASE_URL}/bootstrap-static/")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching bootstrap data: {e}")
            return {}
    
    def fetch_gameweek_data(self, gameweek: int) -> Dict:
        """Fetch specific gameweek data including live stats"""
        try:
            response = self.session.get(f"{self.BASE_URL}/event/{gameweek}/live/")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching gameweek {gameweek} data: {e}")
            return {}
    
    def fetch_player_detailed_data(self, player_id: int) -> Dict:
        """Fetch detailed player data including gameweek history"""
        try:
            response = self.session.get(f"{self.BASE_URL}/element-summary/{player_id}/")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching player {player_id} detailed data: {e}")
            return {}
    
    def parse_teams(self, bootstrap_data: Dict) -> List[FPLTeam]:
        """Parse teams data from bootstrap"""
        teams = []
        for team_data in bootstrap_data.get('teams', []):
            team = FPLTeam(
                id=team_data['id'],
                name=team_data['name'],
                short_name=team_data['short_name'],
                strength=team_data['strength'],
                strength_overall_home=team_data['strength_overall_home'],
                strength_overall_away=team_data['strength_overall_away'],
                strength_attack_home=team_data['strength_attack_home'],
                strength_attack_away=team_data['strength_attack_away'],
                strength_defence_home=team_data['strength_defence_home'],
                strength_defence_away=team_data['strength_defence_away']
            )
            teams.append(team)
            self.teams_data[team.id] = team
        return teams
    
    def parse_positions(self, bootstrap_data: Dict):
        """Parse position data from bootstrap"""
        for pos_data in bootstrap_data.get('element_types', []):
            self.positions_data[pos_data['id']] = {
                'singular_name': pos_data['singular_name'],
                'singular_name_short': pos_data['singular_name_short'],
                'plural_name': pos_data['plural_name'],
                'plural_name_short': pos_data['plural_name_short']
            }
    
    def calculate_defensive_contribution_points(self, player_data: Dict, position_id: int) -> int:
        """
        Calculate new 2025-26 defensive contribution points
        Defenders: 10 CBIT (Clearances, Blocks, Interceptions, Tackles) = 2 points
        Midfielders/Forwards: 12 CBIRT (+ ball Recoveries) = 2 points
        """
        # Get defensive stats from player history
        total_defensive_actions = 0
        
        # These would come from detailed match data - for now estimate based on position
        clearances = player_data.get('clearances', 0)
        blocks = player_data.get('blocks', 0) 
        interceptions = player_data.get('interceptions', 0)
        tackles = player_data.get('tackles', 0)
        
        # CBIT total
        cbit_total = clearances + blocks + interceptions + tackles
        
        if position_id == 2:  # Defender
            # Defenders need 10 CBIT actions for 2 points
            return (cbit_total // 10) * 2
        elif position_id in [3, 4]:  # Midfielder or Forward
            # Mid/Forwards need 12 CBIRT actions (including recoveries)
            recoveries = player_data.get('recoveries', 0)
            cbirt_total = cbit_total + recoveries
            return (cbirt_total // 12) * 2
        
        return 0
    
    def parse_players(self, bootstrap_data: Dict) -> List[FPLPlayer]:
        """Parse all players from bootstrap data with new defensive rules"""
        players = []
        
        for player_data in bootstrap_data.get('elements', []):
            # Get team and position info
            team = self.teams_data.get(player_data['team'], None)
            position = self.positions_data.get(player_data['element_type'], {})
            
            # Calculate defensive contribution points
            defensive_points = self.calculate_defensive_contribution_points(
                player_data, 
                player_data['element_type']
            )
            
            player = FPLPlayer(
                id=player_data['id'],
                web_name=player_data['web_name'],
                first_name=player_data['first_name'],
                second_name=player_data['second_name'],
                team=team.short_name if team else '',
                position=position.get('singular_name_short', ''),
                price=player_data['now_cost'] / 10.0,  # Convert from tenths
                total_points=player_data['total_points'],
                points_per_game=float(player_data.get('points_per_game', 0)),
                selected_by_percent=float(player_data['selected_by_percent']),
                form=float(player_data.get('form', 0)),
                goals_scored=player_data['goals_scored'],
                assists=player_data['assists'],
                clean_sheets=player_data['clean_sheets'],
                goals_conceded=player_data['goals_conceded'],
                own_goals=player_data['own_goals'],
                penalties_saved=player_data['penalties_saved'],
                penalties_missed=player_data['penalties_missed'],
                yellow_cards=player_data['yellow_cards'],
                red_cards=player_data['red_cards'],
                saves=player_data['saves'],
                bonus=player_data['bonus'],
                bps=player_data['bps'],
                influence=float(player_data.get('influence', 0)),
                creativity=float(player_data.get('creativity', 0)),
                threat=float(player_data.get('threat', 0)),
                ict_index=float(player_data.get('ict_index', 0)),
                starts=player_data['starts'],
                expected_goals=float(player_data.get('expected_goals', 0)),
                expected_assists=float(player_data.get('expected_assists', 0)),
                expected_goal_involvements=float(player_data.get('expected_goal_involvements', 0)),
                expected_goals_conceded=float(player_data.get('expected_goals_conceded', 0)),
                potential_defensive_points=defensive_points
            )
            players.append(player)
        
        return players
    
    def get_all_fpl_data(self) -> Dict:
        """Get comprehensive FPL data with new defensive rules applied"""
        print("Fetching official Fantasy Premier League data...")
        
        # Get bootstrap data
        bootstrap_data = self.fetch_bootstrap_data()
        if not bootstrap_data:
            return {}
        
        # Parse teams and positions first
        teams = self.parse_teams(bootstrap_data)
        self.parse_positions(bootstrap_data)
        
        # Parse players with new defensive rules
        players = self.parse_players(bootstrap_data)
        
        # Get current gameweek info
        current_event = None
        for event in bootstrap_data.get('events', []):
            if event.get('is_current', False) or event.get('is_next', False):
                current_event = event
                break
        
        return {
            'players': players,
            'teams': teams,
            'current_gameweek': current_event,
            'total_players': len(players),
            'positions': self.positions_data,
            'last_updated': datetime.now().isoformat(),
            'defensive_rules_applied': True,
            'season': '2025-26'
        }
    
    def get_top_defensive_performers(self, players: List[FPLPlayer], limit: int = 20) -> List[FPLPlayer]:
        """Get players who would benefit most from new defensive contribution rules"""
        # Sort by potential defensive points
        defensive_stars = [p for p in players if p.potential_defensive_points > 0]
        defensive_stars.sort(key=lambda x: x.potential_defensive_points, reverse=True)
        
        return defensive_stars[:limit]
    
    def analyze_position_values(self, players: List[FPLPlayer]) -> Dict:
        """Analyze how new defensive rules affect position values"""
        position_analysis = {}
        
        for position in ['GK', 'DEF', 'MID', 'FWD']:
            pos_players = [p for p in players if p.position == position]
            if not pos_players:
                continue
                
            avg_points = sum(p.total_points for p in pos_players) / len(pos_players)
            avg_defensive_boost = sum(p.potential_defensive_points for p in pos_players) / len(pos_players)
            
            position_analysis[position] = {
                'player_count': len(pos_players),
                'avg_total_points': round(avg_points, 2),
                'avg_defensive_boost': round(avg_defensive_boost, 2),
                'top_performers': sorted(pos_players, key=lambda x: x.total_points, reverse=True)[:5]
            }
        
        return position_analysis


def test_fpl_scraper():
    """Test the FPL scraper functionality"""
    scraper = FPLDataScraper()
    data = scraper.get_all_fpl_data()
    
    if data:
        print(f"Successfully fetched {data['total_players']} players")
        print(f"Current season: {data['season']}")
        print(f"Defensive rules applied: {data['defensive_rules_applied']}")
        
        # Show top defensive performers
        top_defenders = scraper.get_top_defensive_performers(data['players'])
        print(f"\nTop {len(top_defenders)} defensive performers under new rules:")
        for player in top_defenders[:10]:
            print(f"{player.web_name} ({player.team}) - {player.potential_defensive_points} defensive points")
        
        # Position analysis
        analysis = scraper.analyze_position_values(data['players'])
        print(f"\nPosition analysis with new defensive rules:")
        for pos, stats in analysis.items():
            print(f"{pos}: {stats['player_count']} players, avg {stats['avg_defensive_boost']} defensive boost")
    
    return data


if __name__ == "__main__":
    test_fpl_scraper()