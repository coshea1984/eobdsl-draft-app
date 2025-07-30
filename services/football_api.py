import requests
import json
import logging
from app import db
from models import Player, LeagueCoefficient
from datetime import datetime, timezone
import os

class FootballAPIService:
    def __init__(self):
        self.football_data_api_key = os.environ.get('FOOTBALL_DATA_API_KEY', 'demo_key')
        self.api_football_key = os.environ.get('API_FOOTBALL_KEY', 'demo_key')
        
        # Base URLs
        self.football_data_base = 'https://api.football-data.org/v4'
        self.api_football_base = 'https://v3.football.api-sports.io'
        
        # Headers
        self.football_data_headers = {'X-Auth-Token': self.football_data_api_key}
        self.api_football_headers = {
            'X-RapidAPI-Key': self.api_football_key,
            'X-RapidAPI-Host': 'v3.football.api-sports.io'
        }
        
        # Load league coefficients
        self.load_league_coefficients()
    
    def load_league_coefficients(self):
        """Load UEFA league strength coefficients"""
        try:
            with open('data/league_coefficients.json', 'r') as f:
                coefficients_data = json.load(f)
            
            for league_data in coefficients_data['leagues']:
                existing = LeagueCoefficient.query.filter_by(league_name=league_data['name']).first()
                if not existing:
                    coefficient = LeagueCoefficient(
                        league_name=league_data['name'],
                        coefficient=league_data['coefficient'],
                        uefa_ranking=league_data['ranking'],
                        description=league_data['description']
                    )
                    db.session.add(coefficient)
            
            db.session.commit()
            logging.info("League coefficients loaded successfully")
            
        except Exception as e:
            logging.error(f"Error loading league coefficients: {e}")
    
    def get_premier_league_players(self):
        """Fetch Premier League players from Football-Data API"""
        try:
            # Get Premier League teams first
            teams_url = f"{self.football_data_base}/competitions/PL/teams"
            teams_response = requests.get(teams_url, headers=self.football_data_headers)
            
            if teams_response.status_code != 200:
                logging.error(f"Error fetching teams: {teams_response.status_code}")
                return False
            
            teams_data = teams_response.json()
            
            for team in teams_data.get('teams', []):
                team_name = team['name']
                
                # Get players for each team
                if 'squad' in team:
                    for player_data in team['squad']:
                        self.process_player_data(player_data, team_name, 'Premier League')
            
            db.session.commit()
            return True
            
        except Exception as e:
            logging.error(f"Error fetching Premier League players: {e}")
            return False
    
    def get_players_from_api_football(self, league_id, season=2024):
        """Fetch players from API-Football"""
        try:
            # Get teams first
            teams_url = f"{self.api_football_base}/teams"
            teams_params = {'league': league_id, 'season': season}
            
            teams_response = requests.get(
                teams_url, 
                headers=self.api_football_headers,
                params=teams_params
            )
            
            if teams_response.status_code != 200:
                logging.error(f"Error fetching teams: {teams_response.status_code}")
                return False
            
            teams_data = teams_response.json()
            
            for team in teams_data.get('response', []):
                team_id = team['team']['id']
                team_name = team['team']['name']
                
                # Get squad for each team
                squad_url = f"{self.api_football_base}/players/squads"
                squad_params = {'team': team_id}
                
                squad_response = requests.get(
                    squad_url,
                    headers=self.api_football_headers,
                    params=squad_params
                )
                
                if squad_response.status_code == 200:
                    squad_data = squad_response.json()
                    
                    for player_data in squad_data.get('response', []):
                        for player in player_data.get('players', []):
                            self.process_api_football_player(player, team_name, self.get_league_name(league_id))
            
            db.session.commit()
            return True
            
        except Exception as e:
            logging.error(f"Error fetching players from API-Football: {e}")
            return False
    
    def process_player_data(self, player_data, team_name, league_name):
        """Process player data from Football-Data API"""
        try:
            api_id = str(player_data.get('id', ''))
            
            # Check if player already exists
            existing_player = Player.query.filter_by(api_id=api_id).first()
            
            if existing_player:
                # Update existing player
                player = existing_player
            else:
                # Create new player
                player = Player(api_id=api_id)
                db.session.add(player)
            
            # Update player data
            player.name = player_data.get('name', 'Unknown')
            player.position = self.map_position(player_data.get('position', ''))
            player.team = team_name
            player.league = league_name
            player.nationality = player_data.get('nationality', '')
            
            # Calculate age from date of birth
            dob = player_data.get('dateOfBirth')
            if dob:
                birth_year = int(dob.split('-')[0])
                player.age = 2025 - birth_year
            
            # Set league coefficient
            coefficient = LeagueCoefficient.query.filter_by(league_name=league_name).first()
            if coefficient:
                player.league_coefficient = coefficient.coefficient
            
            # Generate basic performance stats (would come from detailed API calls)
            player.market_value = self.estimate_market_value(player.position, league_name)
            player.adjusted_rating = player.market_value * player.league_coefficient
            player.last_updated = datetime.now(timezone.utc)
            
        except Exception as e:
            logging.error(f"Error processing player data: {e}")
    
    def process_api_football_player(self, player_data, team_name, league_name):
        """Process player data from API-Football"""
        try:
            api_id = f"af_{player_data.get('id', '')}"
            
            existing_player = Player.query.filter_by(api_id=api_id).first()
            
            if existing_player:
                player = existing_player
            else:
                player = Player(api_id=api_id)
                db.session.add(player)
            
            player.name = player_data.get('name', 'Unknown')
            player.position = self.map_position(player_data.get('position', ''))
            player.team = team_name
            player.league = league_name
            player.age = player_data.get('age', 25)
            
            # Set league coefficient
            coefficient = LeagueCoefficient.query.filter_by(league_name=league_name).first()
            if coefficient:
                player.league_coefficient = coefficient.coefficient
            
            player.market_value = self.estimate_market_value(player.position, league_name)
            player.adjusted_rating = player.market_value * player.league_coefficient
            player.last_updated = datetime.now(timezone.utc)
            
        except Exception as e:
            logging.error(f"Error processing API-Football player: {e}")
    
    def map_position(self, position):
        """Map various position formats to standard positions"""
        position = position.upper()
        
        if any(pos in position for pos in ['GK', 'GOALKEEPER']):
            return 'GK'
        elif any(pos in position for pos in ['DEF', 'DEFENDER', 'CB', 'LB', 'RB', 'LWB', 'RWB']):
            return 'DEF'
        elif any(pos in position for pos in ['MID', 'MIDFIELDER', 'CM', 'CDM', 'CAM', 'LM', 'RM']):
            return 'MID'
        elif any(pos in position for pos in ['FWD', 'FORWARD', 'STRIKER', 'WINGER', 'LW', 'RW', 'CF', 'ST']):
            return 'FWD'
        else:
            return 'MID'  # Default to midfielder
    
    def estimate_market_value(self, position, league):
        """Estimate market value based on position and league"""
        base_values = {
            'GK': 15.0,
            'DEF': 20.0,
            'MID': 25.0,
            'FWD': 30.0
        }
        
        league_multipliers = {
            'Premier League': 1.5,
            'Bundesliga': 1.2,
            'Serie A': 1.3,
            'La Liga': 1.4,
            'Ligue 1': 1.1
        }
        
        base = base_values.get(position, 20.0)
        multiplier = league_multipliers.get(league, 1.0)
        
        return base * multiplier
    
    def get_league_name(self, league_id):
        """Map league IDs to names"""
        league_map = {
            39: 'Premier League',
            78: 'Bundesliga',
            135: 'Serie A',
            140: 'La Liga',
            61: 'Ligue 1'
        }
        return league_map.get(league_id, 'Unknown League')
    
    def refresh_player_data(self):
        """Refresh player database from all sources"""
        try:
            logging.info("Starting player data refresh...")
            
            # Get Premier League players
            self.get_premier_league_players()
            
            # Get players from other major leagues
            major_leagues = [39, 78, 135, 140, 61]  # EPL, Bundesliga, Serie A, La Liga, Ligue 1
            
            for league_id in major_leagues:
                self.get_players_from_api_football(league_id)
            
            logging.info("Player data refresh completed")
            return True
            
        except Exception as e:
            logging.error(f"Error refreshing player data: {e}")
            return False
