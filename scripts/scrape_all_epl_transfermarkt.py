#!/usr/bin/env python3
"""
Comprehensive Transfermarkt scraper for all Premier League players
Estimates timing and provides progress tracking
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.transfermarkt_scraper import get_transfermarkt_profile
import csv
import json
import time
from datetime import datetime, timedelta
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class EPLTransfermarktScraper:
    """Scrape Transfermarkt data for all EPL players"""
    
    def __init__(self):
        self.results = []
        self.errors = []
        self.start_time = None
        self.players_processed = 0
        self.rate_limit_delay = 5  # seconds between requests (increased for stability)
        
    def get_epl_player_list(self):
        """Get list of EPL players from FBref data or predefined list"""
        try:
            # Try to read from FBref data first
            players = []
            if os.path.exists('fbref_data.csv'):
                with open('fbref_data.csv', 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if 'Player' in row:
                            players.append(row['Player'])
            
            if players:
                logging.info(f"Found {len(players)} players from FBref data")
                return players
            
            # Fallback to comprehensive EPL player list
            logging.info("Using comprehensive EPL player list")
            return self.get_comprehensive_epl_players()
            
        except Exception as e:
            logging.error(f"Error getting player list: {e}")
            return self.get_comprehensive_epl_players()
    
    def get_comprehensive_epl_players(self):
        """Comprehensive list of top EPL players by team"""
        return [
            # Arsenal
            'Bukayo Saka', 'Martin Odegaard', 'Gabriel Jesus', 'William Saliba',
            'Gabriel Martinelli', 'Thomas Partey', 'Declan Rice', 'Gabriel Magalhaes',
            'Aaron Ramsdale', 'Ben White', 'Kai Havertz', 'Leandro Trossard',
            
            # Manchester City
            'Erling Haaland', 'Kevin De Bruyne', 'Rodri', 'Phil Foden',
            'Jack Grealish', 'Ruben Dias', 'John Stones', 'Kyle Walker',
            'Bernardo Silva', 'Julian Alvarez', 'Ederson', 'Jeremy Doku',
            
            # Liverpool
            'Mohamed Salah', 'Virgil van Dijk', 'Sadio Mane', 'Roberto Firmino',
            'Jordan Henderson', 'Fabinho', 'Thiago Alcantara', 'Andy Robertson',
            'Trent Alexander-Arnold', 'Alisson', 'Diogo Jota', 'Luis Diaz',
            'Darwin Nunez', 'Cody Gakpo', 'Alexis Mac Allister', 'Dominik Szoboszlai',
            
            # Manchester United
            'Bruno Fernandes', 'Marcus Rashford', 'Casemiro', 'Raphael Varane',
            'Jadon Sancho', 'Antony', 'Christian Eriksen', 'Lisandro Martinez',
            'Andre Onana', 'Diogo Dalot', 'Luke Shaw', 'Mason Mount',
            'Rasmus Hojlund', 'Alejandro Garnacho',
            
            # Chelsea
            'Cole Palmer', 'Enzo Fernandez', 'Christopher Nkunku', 'Nicolas Jackson',
            'Thiago Silva', 'Reece James', 'Ben Chilwell', 'Conor Gallagher',
            'Robert Sanchez', 'Moises Caicedo', 'Romeo Lavia', 'Raheem Sterling',
            'Mykhailo Mudryk', 'Noni Madueke',
            
            # Newcastle United
            'Alexander Isak', 'Bruno Guimaraes', 'Callum Wilson', 'Anthony Gordon',
            'Kieran Trippier', 'Sven Botman', 'Nick Pope', 'Miguel Almiron',
            'Sean Longstaff', 'Joelinton', 'Fabian Schar', 'Dan Burn',
            
            # Tottenham
            'Harry Kane', 'Son Heung-min', 'Dejan Kulusevski', 'James Maddison',
            'Cristian Romero', 'Yves Bissouma', 'Pedro Porro', 'Micky van de Ven',
            'Guglielmo Vicario', 'Brennan Johnson', 'Pape Matar Sarr',
            
            # Aston Villa
            'Ollie Watkins', 'Jack Grealish', 'John McGinn', 'Emiliano Martinez',
            'Tyrone Mings', 'Douglas Luiz', 'Leon Bailey', 'Moussa Diaby',
            'Pau Torres', 'Ezri Konsa', 'Lucas Digne',
            
            # Brighton
            'Kaoru Mitoma', 'Alexis Mac Allister', 'Moises Caicedo', 'Lewis Dunk',
            'Pascal Gross', 'Solly March', 'Robert Sanchez', 'Evan Ferguson',
            'Facundo Buonanotte', 'Pervis Estupinan',
            
            # West Ham
            'Declan Rice', 'Jarrod Bowen', 'Lucas Paqueta', 'Mohammed Kudus',
            'Tomas Soucek', 'Kurt Zouma', 'Vladimir Coufal', 'Alphonse Areola',
            'Michail Antonio', 'Said Benrahma',
            
            # Crystal Palace
            'Wilfried Zaha', 'Eberechi Eze', 'Michael Olise', 'Marc Guehi',
            'Vicente Guaita', 'Jordan Ayew', 'Tyrick Mitchell', 'Joel Ward',
            
            # Brentford
            'Ivan Toney', 'Bryan Mbeumo', 'Yoane Wissa', 'Christian Norgaard',
            'Ben Mee', 'Thomas Frank', 'Rico Henry', 'Mark Flekken',
            
            # Fulham
            'Aleksandar Mitrovic', 'Andreas Pereira', 'Willian', 'Bernd Leno',
            'Calvin Bassey', 'Joao Palhinha', 'Bobby Decordova-Reid',
            
            # Wolves
            'Raul Jimenez', 'Pedro Neto', 'Ruben Neves', 'Jose Sa',
            'Max Kilman', 'Matheus Cunha', 'Hwang Hee-chan',
            
            # Nottingham Forest
            'Brennan Johnson', 'Morgan Gibbs-White', 'Taiwo Awoniyi',
            'Matz Sels', 'Murillo', 'Callum Hudson-Odoi',
            
            # Everton
            'Dominic Calvert-Lewin', 'Jordan Pickford', 'Amadou Onana',
            'James Tarkowski', 'Dwight McNeil', 'Abdoulaye Doucoure',
            
            # Luton Town
            'Carlton Morris', 'Elijah Adebayo', 'Alfie Doughty', 'Thomas Kaminski',
            'Teden Mengi', 'Ross Barkley',
            
            # Sheffield United
            'Oli McBurnie', 'Gustavo Hamer', 'Anel Ahmedhodzic',
            'Wes Foderingham', 'Jack Robinson',
            
            # Burnley
            'Zeki Amdouni', 'Luca Koleosho', 'Josh Brownhill',
            'James Trafford', 'Dara O\'Shea'
        ]
    
    def estimate_duration(self, player_count):
        """Estimate how long the scraping will take"""
        total_seconds = player_count * self.rate_limit_delay
        
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        remaining_seconds = total_seconds % 60
        
        return {
            'total_seconds': total_seconds,
            'hours': hours,
            'minutes': minutes,
            'seconds': remaining_seconds,
            'formatted': f"{hours}h {minutes}m {remaining_seconds}s" if hours > 0 else f"{minutes}m {remaining_seconds}s"
        }
    
    def scrape_batch(self, players, batch_name="batch"):
        """Scrape a specific batch of players"""
        total_players = len(players)
        duration_estimate = self.estimate_duration(total_players)
        
        print(f"\nTransfermarkt Scraper - {batch_name}")
        print(f"=" * 50)
        print(f"Players to process: {total_players}")
        print(f"Estimated duration: {duration_estimate['formatted']}")
        print(f"Rate limit: {self.rate_limit_delay} seconds between requests")
        print(f"=" * 50)
        
        self.start_time = time.time()
        
        for i, player in enumerate(players, 1):
            try:
                print(f"\n[{i}/{total_players}] Processing: {player}")
                
                profile_data = get_transfermarkt_profile(player)
                
                if 'error' in profile_data:
                    print(f"  Error: {profile_data['error']}")
                    self.errors.append({
                        'player': player,
                        'error': profile_data['error'],
                        'timestamp': datetime.now().isoformat()
                    })
                else:
                    print(f"  Found: {profile_data['found_name']}")
                    print(f"  Club: {profile_data['current_club']}")
                    print(f"  Injuries: {profile_data['injury_history']['total_injuries']} ({profile_data['injury_history']['total_days_missed']} days)")
                    
                    self.results.append(profile_data)
                
                self.players_processed += 1
                
                # Rate limiting with progressive backoff
                if i < total_players:
                    delay = self.rate_limit_delay
                    # Increase delay after every 20 players to be more respectful
                    if i % 20 == 0:
                        delay += 2
                    time.sleep(delay)
                    
            except Exception as e:
                print(f"  Exception: {e}")
                self.errors.append({
                    'player': player,
                    'error': f"Exception: {str(e)}",
                    'timestamp': datetime.now().isoformat()
                })
        
        self.save_results(batch_name)
        self.print_summary()
    
    def save_results(self, batch_name="results"):
        """Save results to CSV and JSON"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Save detailed JSON
            json_filename = f'transfermarkt_{batch_name}_{timestamp}.json'
            with open(json_filename, 'w') as f:
                json.dump({
                    'results': self.results,
                    'errors': self.errors,
                    'metadata': {
                        'total_processed': self.players_processed,
                        'successful': len(self.results),
                        'failed': len(self.errors),
                        'success_rate': len(self.results) / self.players_processed * 100 if self.players_processed > 0 else 0,
                        'duration_seconds': time.time() - self.start_time if self.start_time else 0
                    }
                }, f, indent=2, default=str)
            
            # Save CSV
            if self.results:
                csv_filename = f'transfermarkt_{batch_name}_{timestamp}.csv'
                with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
                    fieldnames = ['searched_name', 'found_name', 'current_club', 'market_value', 
                                'total_injuries', 'total_days_missed', 'transfer_count', 'profile_url']
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    
                    for result in self.results:
                        writer.writerow({
                            'searched_name': result.get('searched_name', ''),
                            'found_name': result.get('found_name', ''),
                            'current_club': result.get('current_club', ''),
                            'market_value': result.get('market_value', ''),
                            'total_injuries': result.get('injury_history', {}).get('total_injuries', 0),
                            'total_days_missed': result.get('injury_history', {}).get('total_days_missed', 0),
                            'transfer_count': len(result.get('transfer_history', [])),
                            'profile_url': result.get('profile_url', '')
                        })
            
            print(f"\nResults saved:")
            print(f"  JSON: {json_filename}")
            if self.results:
                print(f"  CSV: {csv_filename}")
                
        except Exception as e:
            logging.error(f"Error saving results: {e}")
    
    def print_summary(self):
        """Print final summary"""
        elapsed = time.time() - self.start_time if self.start_time else 0
        
        print(f"\n" + "=" * 50)
        print(f"FINAL SUMMARY")
        print(f"=" * 50)
        print(f"Successful profiles: {len(self.results)}")
        print(f"Failed requests: {len(self.errors)}")
        print(f"Success rate: {len(self.results) / self.players_processed * 100:.1f}%")
        print(f"Total duration: {elapsed/60:.1f} minutes")
        print(f"Average per player: {elapsed/self.players_processed:.1f} seconds")
        
        if self.results:
            # Injury statistics
            total_injuries = sum(r.get('injury_history', {}).get('total_injuries', 0) for r in self.results)
            total_days = sum(r.get('injury_history', {}).get('total_days_missed', 0) for r in self.results)
            
            print(f"\nInjury Statistics:")
            print(f"  Total injuries tracked: {total_injuries}")
            print(f"  Total days missed: {total_days}")
            print(f"  Average per player: {total_injuries/len(self.results):.1f} injuries")
            print(f"  Average days per player: {total_days/len(self.results):.1f} days")

def main():
    """Main execution function"""
    scraper = EPLTransfermarktScraper()
    
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        
        if mode == 'test':
            # Quick test with 5 players
            test_players = ['Mohamed Salah', 'Cole Palmer', 'Bukayo Saka', 'Erling Haaland', 'Alexander Isak']
            scraper.scrape_batch(test_players, "test_batch")
            
        elif mode == 'small':
            # Small batch with top 20 players
            all_players = scraper.get_comprehensive_epl_players()
            scraper.scrape_batch(all_players[:20], "small_batch")
            
        elif mode == 'full':
            # Full scrape of all players
            all_players = scraper.get_comprehensive_epl_players()
            scraper.scrape_batch(all_players, "full_batch")
            
        else:
            try:
                num_players = int(mode)
                all_players = scraper.get_comprehensive_epl_players()
                scraper.scrape_batch(all_players[:num_players], f"custom_{num_players}")
            except ValueError:
                print(f"Invalid argument: {mode}")
                show_usage()
    else:
        show_usage()

def show_usage():
    """Show usage information and timing estimates"""
    scraper = EPLTransfermarktScraper()
    all_players = scraper.get_comprehensive_epl_players()
    
    # Estimate timing for different scenarios
    duration_5 = scraper.estimate_duration(5)
    duration_20 = scraper.estimate_duration(20)
    duration_50 = scraper.estimate_duration(50)
    duration_all = scraper.estimate_duration(len(all_players))
    
    print(f"EPL Transfermarkt Scraper - Timing Analysis")
    print(f"=" * 50)
    print(f"Total available players: {len(all_players)}")
    print(f"Rate limit: {scraper.rate_limit_delay} seconds between requests")
    print(f"")
    print(f"Timing estimates:")
    print(f"  5 players (test): {duration_5['formatted']}")
    print(f"  20 players (small): {duration_20['formatted']}")
    print(f"  50 players: {duration_50['formatted']}")  
    print(f"  All {len(all_players)} players (full): {duration_all['formatted']}")
    print(f"")
    print(f"Usage:")
    print(f"  python scripts/scrape_all_epl_transfermarkt.py test     # 5 players (~15 seconds)")
    print(f"  python scripts/scrape_all_epl_transfermarkt.py small    # 20 players (~1 minute)")
    print(f"  python scripts/scrape_all_epl_transfermarkt.py 10       # Custom number")
    print(f"  python scripts/scrape_all_epl_transfermarkt.py full     # All {len(all_players)} players (~{duration_all['formatted']})")
    print(f"")
    print(f"Results will be saved as CSV and JSON files with timestamps.")
    print(f"Data includes: club, market value, transfer history, injury statistics")

if __name__ == '__main__':
    main()