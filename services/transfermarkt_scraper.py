#!/usr/bin/env python3
"""
Transfermarkt.com player profile scraper
Extracts comprehensive player data including market value, clubs, and injury history
"""

import requests
from bs4 import BeautifulSoup
import re
import logging
from urllib.parse import urljoin, quote
import time
from datetime import datetime

class TransfermarktScraper:
    """Scraper for Transfermarkt player profiles"""
    
    def __init__(self):
        self.base_url = "https://www.transfermarkt.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def search_player(self, player_name):
        """Search for a player on Transfermarkt"""
        try:
            # Use the global search URL
            search_url = f"{self.base_url}/schnellsuche/ergebnis/schnellsuche"
            params = {
                'query': player_name
            }
            
            logging.info(f"Searching Transfermarkt for: {player_name}")
            response = self.session.get(search_url, params=params, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find player results table
            results_table = soup.find('table', {'class': 'items'})
            if not results_table:
                logging.warning(f"No search results found for {player_name}")
                return None
            
            # Get all rows (skip header)
            all_rows = results_table.find_all('tr')
            if len(all_rows) < 2:
                logging.warning(f"No player rows found for {player_name}")
                return None
            
            # First data row (skip header)
            first_result = all_rows[1]
            
            # Extract player link - find the profile link
            player_link = first_result.find('a', href=re.compile(r'/profil/spieler/'))
            if not player_link:
                # Alternative: any link with player name
                all_links = first_result.find_all('a')
                for link in all_links:
                    href = link.get('href', '')
                    if '/profil/spieler/' in href:
                        player_link = link
                        break
            
            if not player_link:
                logging.warning(f"No player profile link found for {player_name}")
                return None
            
            player_url = urljoin(self.base_url, player_link['href'])
            player_display_name = player_link.get_text(strip=True)
            
            return {
                'url': player_url,
                'name': player_display_name,
                'search_name': player_name
            }
            
        except Exception as e:
            logging.error(f"Error searching for player {player_name}: {e}")
            return None
    
    def extract_market_value(self, soup):
        """Extract current market value from player profile"""
        try:
            # Look for market value in different sections
            # Try the main market value display
            mv_selectors = [
                '.tm-player-market-value-development__current-value',
                '.marktwert',
                '.hauptwert'
            ]
            
            for selector in mv_selectors:
                mv_elem = soup.select_one(selector)
                if mv_elem:
                    value_text = mv_elem.get_text(strip=True)
                    if value_text and value_text != '-':
                        return value_text
            
            # Look in data table
            info_table = soup.find('table', {'class': 'auflistung'})
            if info_table:
                rows = info_table.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 2:
                        label = cells[0].get_text(strip=True).lower()
                        if 'market value' in label or 'marktwert' in label:
                            return cells[1].get_text(strip=True)
            
            return "Not disclosed"
        except Exception as e:
            logging.error(f"Error extracting market value: {e}")
            return "Error extracting"
    
    def extract_current_club(self, soup):
        """Extract current club information"""
        try:
            # Look for club in the header section
            header_section = soup.find('div', {'class': 'data-header'})
            if header_section:
                club_links = header_section.find_all('a', href=re.compile(r'/verein/'))
                for link in club_links:
                    club_name = link.get_text(strip=True)
                    # Skip national team entries
                    if club_name and not any(word in club_name.lower() for word in ['national', 'egypt', 'england', 'brazil']):
                        return club_name
            
            # Alternative: look for club in player info section
            info_table = soup.find('table', {'class': 'auflistung'})
            if info_table:
                rows = info_table.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 2:
                        label = cells[0].get_text(strip=True).lower()
                        if 'club' in label or 'current' in label:
                            club_link = cells[1].find('a')
                            if club_link:
                                return club_link.get_text(strip=True)
            
            return "Free agent"
        except Exception as e:
            logging.error(f"Error extracting current club: {e}")
            return "Error extracting"
    
    def extract_transfer_history(self, soup):
        """Extract last 3 clubs from transfer history"""
        try:
            transfers = []
            
            # Look for transfer history table
            transfer_table = soup.find('div', {'class': 'tm-player-transfer-history-grid'})
            if not transfer_table:
                # Alternative selector
                transfer_table = soup.find('table', {'class': 'items'})
            
            if transfer_table:
                # Extract transfer rows
                transfer_rows = transfer_table.find_all('tr')[1:4]  # Skip header, get first 3
                
                for row in transfer_rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 4:
                        # Extract season, from club, to club
                        season = cells[0].get_text(strip=True) if cells[0] else ""
                        from_club = cells[1].get_text(strip=True) if cells[1] else ""
                        to_club = cells[2].get_text(strip=True) if cells[2] else ""
                        
                        if from_club and to_club:
                            transfers.append({
                                'season': season,
                                'from_club': from_club,
                                'to_club': to_club
                            })
            
            return transfers[:3]  # Return max 3 transfers
            
        except Exception as e:
            logging.error(f"Error extracting transfer history: {e}")
            return []
    
    def extract_injury_history(self, soup, profile_url):
        """Extract injury history data"""
        try:
            # Transfermarkt injury data is often on a separate page
            injury_url = profile_url.replace('/profil/', '/verletzungen/')
            
            logging.info(f"Fetching injury data from: {injury_url}")
            injury_response = self.session.get(injury_url, timeout=30)
            
            if injury_response.status_code == 200:
                injury_soup = BeautifulSoup(injury_response.text, 'html.parser')
                
                # Look for injury table
                injury_table = injury_soup.find('table', {'class': 'items'})
                if injury_table:
                    injury_rows = injury_table.find_all('tr')[1:]  # Skip header
                    
                    total_injuries = len(injury_rows)
                    total_days = 0
                    
                    for row in injury_rows:
                        cells = row.find_all('td')
                        if len(cells) >= 4:
                            # Try to extract days missed
                            days_cell = cells[-2] if len(cells) > 3 else cells[-1]
                            days_text = days_cell.get_text(strip=True)
                            
                            # Extract numeric days
                            days_match = re.search(r'(\d+)', days_text)
                            if days_match:
                                total_days += int(days_match.group(1))
                    
                    return {
                        'total_injuries': total_injuries,
                        'total_days_missed': total_days
                    }
            
            return {
                'total_injuries': 0,
                'total_days_missed': 0
            }
            
        except Exception as e:
            logging.error(f"Error extracting injury history: {e}")
            return {
                'total_injuries': 0,
                'total_days_missed': 0
            }
    
    def get_player_profile(self, player_url):
        """Extract complete player profile data"""
        try:
            logging.info(f"Fetching player profile: {player_url}")
            response = self.session.get(player_url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract all data
            current_club = self.extract_current_club(soup)
            market_value = self.extract_market_value(soup)
            transfer_history = self.extract_transfer_history(soup)
            injury_history = self.extract_injury_history(soup, player_url)
            
            return {
                'current_club': current_club,
                'market_value': market_value,
                'transfer_history': transfer_history,
                'injury_history': injury_history,
                'profile_url': player_url,
                'scraped_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logging.error(f"Error fetching player profile: {e}")
            return None

def get_transfermarkt_profile(player_name):
    """
    Main function to get Transfermarkt profile data for a player
    
    Args:
        player_name (str): Name of the player to search for
        
    Returns:
        dict: Player profile data including club, market value, transfers, injuries
    """
    scraper = TransfermarktScraper()
    
    # Add small delay to be respectful
    time.sleep(1)
    
    # Search for player
    search_result = scraper.search_player(player_name)
    if not search_result:
        return {
            'error': f'No player found for "{player_name}"',
            'searched_name': player_name
        }
    
    # Get profile data
    profile_data = scraper.get_player_profile(search_result['url'])
    if not profile_data:
        return {
            'error': f'Could not extract profile data for "{search_result["name"]}"',
            'searched_name': player_name,
            'found_name': search_result['name']
        }
    
    # Combine search and profile data
    result = {
        'searched_name': player_name,
        'found_name': search_result['name'],
        **profile_data
    }
    
    return result

# Example usage and testing
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    # Test with a well-known player
    test_players = ['Mohamed Salah', 'Erling Haaland', 'Cole Palmer']
    
    for player in test_players:
        print(f"\n--- Testing: {player} ---")
        result = get_transfermarkt_profile(player)
        
        if 'error' in result:
            print(f"Error: {result['error']}")
        else:
            print(f"Found: {result['found_name']}")
            print(f"Club: {result['current_club']}")
            print(f"Market Value: {result['market_value']}")
            print(f"Transfers: {len(result['transfer_history'])} found")
            print(f"Injuries: {result['injury_history']['total_injuries']} ({result['injury_history']['total_days_missed']} days)")
        
        time.sleep(2)  # Be respectful between requests