"""
Comprehensive data integration service for Fantasy EPL Draft Assistant
Integrates data from FBref, Understat, FPL API, and other sources
"""

import requests
import json
import time
import logging
from datetime import datetime
from bs4 import BeautifulSoup
import re

class DataIntegrator:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def get_fpl_official_data(self):
        """Get official FPL data - most reliable source for 2024-25 season"""
        try:
            # Official FPL API endpoint - public, no key needed
            url = "https://fantasy.premierleague.com/api/bootstrap-static/"
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                players = []
                teams = {team['id']: team for team in data['teams']}
                
                for player in data['elements']:
                    team = teams.get(player['team'])
                    
                    # Only include players who are available (status = 'a')
                    if player.get('status') == 'a':
                        players.append({
                            'fpl_id': player['id'],
                            'name': f"{player['first_name']} {player['second_name']}",
                            'position': self._convert_fpl_position(player['element_type']),
                            'team_name': team['name'] if team else 'Unknown',
                            'team_short': team['short_name'] if team else 'UNK',
                            'fpl_price': player['now_cost'] / 10.0,  # FPL prices are in tenths
                            'total_points': player['total_points'],
                            'points_per_game': float(player['points_per_game']) if player['points_per_game'] else 0.0,
                            'selected_by_percent': float(player['selected_by_percent']),
                            'form': float(player['form']) if player['form'] else 0.0,
                            'goals_scored': player['goals_scored'],
                            'assists': player['assists'],
                            'clean_sheets': player['clean_sheets'],
                            'minutes': player['minutes'],
                            'bonus_points': player['bonus'],
                            'bps': player['bps'],
                            'ict_index': float(player['ict_index']) if player['ict_index'] else 0.0,
                            'saves': player.get('saves', 0),
                            'goals_conceded': player.get('goals_conceded', 0),
                            'yellow_cards': player.get('yellow_cards', 0),
                            'red_cards': player.get('red_cards', 0),
                            'transfers_in': player.get('transfers_in', 0),
                            'transfers_out': player.get('transfers_out', 0),
                            'injury_status': player.get('news', ''),
                            'team_strength': team.get('strength', 3) if team else 3,
                            'season': '2024-25'
                        })
                
                logging.info(f"Successfully fetched {len(players)} active players from FPL API for 2024-25 season")
                return {
                    'players': players,
                    'teams': list(teams.values()),
                    'source': 'FPL_Official',
                    'season': '2024-25',
                    'updated': datetime.now().isoformat()
                }
            else:
                logging.error(f"FPL API error: {response.status_code}")
                return None
                
        except Exception as e:
            logging.error(f"Error fetching FPL data: {e}")
            return None
    
    def _convert_fpl_position(self, element_type):
        """Convert FPL position ID to our position format"""
        position_map = {
            1: 'GK',   # Goalkeeper
            2: 'DEF',  # Defender
            3: 'MID',  # Midfielder
            4: 'FWD'   # Forward
        }
        return position_map.get(element_type, 'MID')
    
    def get_player_detailed_stats(self, player_id):
        """Get detailed stats for a specific player"""
        try:
            url = f"https://fantasy.premierleague.com/api/element-summary/{player_id}/"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            return None
            
        except Exception as e:
            logging.error(f"Error fetching player {player_id} details: {e}")
            return None
    
    def get_current_fixtures(self):
        """Get current gameweek fixtures"""
        try:
            url = "https://fantasy.premierleague.com/api/fixtures/"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            return None
            
        except Exception as e:
            logging.error(f"Error fetching fixtures: {e}")
            return None
    
    def get_fbref_defensive_stats(self):
        """Get defensive stats from FBref for 2025-26 CBIT/CBIRT calculations"""
        try:
            # FBref Premier League defensive stats
            url = "https://fbref.com/en/comps/9/defense/Premier-League-Stats"
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find the defensive stats table
                table = soup.find('table', {'id': 'stats_defense'})
                if not table:
                    logging.warning("Could not find defensive stats table on FBref")
                    return None
                
                defensive_stats = []
                rows = table.find('tbody').find_all('tr')
                
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) < 10:
                        continue
                    
                    try:
                        player_name = cells[0].get_text(strip=True)
                        team = cells[1].get_text(strip=True)
                        
                        # Defensive actions for CBIT/CBIRT calculation
                        tackles = self._safe_int(cells[6].get_text(strip=True))
                        interceptions = self._safe_int(cells[7].get_text(strip=True))
                        blocks = self._safe_int(cells[8].get_text(strip=True))
                        clearances = self._safe_int(cells[9].get_text(strip=True))
                        
                        # Calculate potential defensive points based on 2025-26 rules
                        total_defensive_actions = tackles + interceptions + blocks + clearances
                        
                        defensive_stats.append({
                            'name': player_name,
                            'team': team,
                            'tackles': tackles,
                            'interceptions': interceptions,
                            'blocks': blocks,
                            'clearances': clearances,
                            'total_defensive_actions': total_defensive_actions,
                            'potential_defensive_points': self._calculate_defensive_points(total_defensive_actions, 'DEF')
                        })
                        
                    except Exception as e:
                        logging.warning(f"Error parsing FBref row: {e}")
                        continue
                
                logging.info(f"Successfully fetched {len(defensive_stats)} defensive stats from FBref")
                return defensive_stats
            
        except Exception as e:
            logging.error(f"Error fetching FBref data: {e}")
            return None
    
    def get_understat_xg_data(self):
        """Get expected goals data from Understat"""
        try:
            url = "https://understat.com/league/EPL"
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                # Understat embeds data in JavaScript - extract it
                content = response.text
                
                # Find player data in the JavaScript
                xg_pattern = r'playersData\s*=\s*JSON\.parse\(\'(.*?)\'\)'
                match = re.search(xg_pattern, content)
                
                if match:
                    data_str = match.group(1).encode().decode('unicode_escape')
                    players_data = json.loads(data_str)
                    
                    xg_stats = []
                    for player in players_data:
                        xg_stats.append({
                            'name': player['player_name'],
                            'team': player['team_title'],
                            'expected_goals': float(player['xG']),
                            'expected_assists': float(player['xA']),
                            'goals': int(player['goals']),
                            'assists': int(player['assists']),
                            'shots': int(player['shots']),
                            'npg': int(player['npg']),  # Non-penalty goals
                            'npxg': float(player['npxG']),  # Non-penalty xG
                            'xg_per_90': float(player['xG_per_90']),
                            'xa_per_90': float(player['xA_per_90'])
                        })
                    
                    logging.info(f"Successfully fetched {len(xg_stats)} xG stats from Understat")
                    return xg_stats
                
        except Exception as e:
            logging.error(f"Error fetching Understat data: {e}")
            return None
    
    def _convert_fpl_position(self, element_type):
        """Convert FPL position codes to standard positions"""
        position_map = {1: 'GK', 2: 'DEF', 3: 'MID', 4: 'FWD'}
        return position_map.get(element_type, 'MID')
    
    def _safe_int(self, value):
        """Safely convert string to int"""
        try:
            return int(value.replace(',', ''))
        except:
            return 0
    
    def _safe_float(self, value):
        """Safely convert string to float"""
        try:
            return float(value.replace(',', ''))
        except:
            return 0.0
    
    def _calculate_defensive_points(self, total_actions, position):
        """Calculate potential defensive contribution points for 2025-26 rules"""
        if position in ['DEF', 'GK']:
            # Defenders: 2 points for every 10 CBIT actions
            return int(total_actions / 10) * 2
        elif position in ['MID', 'FWD']:
            # Midfielders/Forwards: 2 points for every 12 CBIRT actions
            return int(total_actions / 12) * 2
        else:
            return 0
    
    def perform_comprehensive_sync(self):
        """Perform full data sync from all sources"""
        results = {
            'fpl_data': None,
            'defensive_stats': None,
            'xg_data': None,
            'errors': []
        }
        
        # Get FPL official data first (most reliable)
        logging.info("Fetching FPL official data...")
        results['fpl_data'] = self.get_fpl_official_data()
        
        # Add delay to be respectful to servers
        time.sleep(2)
        
        # Get FBref defensive stats
        logging.info("Fetching FBref defensive stats...")
        results['defensive_stats'] = self.get_fbref_defensive_stats()
        
        time.sleep(3)
        
        # Get Understat xG data
        logging.info("Fetching Understat xG data...")
        results['xg_data'] = self.get_understat_xg_data()
        
        return results