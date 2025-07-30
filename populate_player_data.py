#!/usr/bin/env python3
"""
Populate missing player data from ranked_players.csv and web sources
"""

import pandas as pd
import requests
from models import Player, db
from main import app
import logging

logging.basicConfig(level=logging.INFO)

# Age and nationality data for popular EPL players
PLAYER_DATA = {
    'Bruno Borges Fernandes': {'age': 30, 'nationality': 'Portugal'},
    'Mohamed Salah': {'age': 32, 'nationality': 'Egypt'},
    'Cole Palmer': {'age': 22, 'nationality': 'England'},
    'Erling Haaland': {'age': 24, 'nationality': 'Norway'},
    'Harry Kane': {'age': 31, 'nationality': 'England'},
    'Bukayo Saka': {'age': 23, 'nationality': 'England'},
    'Martin Ødegaard': {'age': 25, 'nationality': 'Norway'},
    'Kai Havertz': {'age': 25, 'nationality': 'Germany'},
    'Gabriel Fernando de Jesus': {'age': 27, 'nationality': 'Brazil'},
    'Son Heung-min': {'age': 32, 'nationality': 'South Korea'},
    'Virgil van Dijk': {'age': 33, 'nationality': 'Netherlands'},
    'Kevin De Bruyne': {'age': 33, 'nationality': 'Belgium'},
    'Alexander Isak': {'age': 25, 'nationality': 'Sweden'},
    'Ollie Watkins': {'age': 29, 'nationality': 'England'},
    'Darwin Núñez': {'age': 25, 'nationality': 'Uruguay'},
    'Diogo Jota': {'age': 28, 'nationality': 'Portugal'},
    'Phil Foden': {'age': 24, 'nationality': 'England'},
    'Marcus Rashford': {'age': 27, 'nationality': 'England'},
    'Jamal Musiala': {'age': 21, 'nationality': 'Germany'},
    'Raheem Sterling': {'age': 30, 'nationality': 'England'},
    'Riyad Mahrez': {'age': 34, 'nationality': 'Algeria'},
    'Gabriel Martinelli Silva': {'age': 23, 'nationality': 'Brazil'},
    'Leandro Trossard': {'age': 30, 'nationality': 'Belgium'},
    'Ivan Toney': {'age': 28, 'nationality': 'England'},
    'Dominic Solanke': {'age': 27, 'nationality': 'England'},
    'Anthony Gordon': {'age': 23, 'nationality': 'England'},
    'Luis Díaz': {'age': 27, 'nationality': 'Colombia'},
    'Cody Gakpo': {'age': 25, 'nationality': 'Netherlands'},
    'James Maddison': {'age': 28, 'nationality': 'England'},
    'Jarrod Bowen': {'age': 28, 'nationality': 'England'},
    'Pedro Porro': {'age': 25, 'nationality': 'Spain'},
    'Trent Alexander-Arnold': {'age': 26, 'nationality': 'England'},
    'Andrew Robertson': {'age': 30, 'nationality': 'Scotland'},
    'Reece James': {'age': 25, 'nationality': 'England'},
    'Kyle Walker': {'age': 34, 'nationality': 'England'},
    'John Stones': {'age': 30, 'nationality': 'England'},
    'William Saliba': {'age': 23, 'nationality': 'France'},
    'Gabriel dos Santos Magalhães': {'age': 27, 'nationality': 'Brazil'},
    'Rúben Dias': {'age': 27, 'nationality': 'Portugal'},
    'Joško Gvardiol': {'age': 22, 'nationality': 'Croatia'},
    'Cristian Romero': {'age': 26, 'nationality': 'Argentina'},
    'Micky van de Ven': {'age': 23, 'nationality': 'Netherlands'},
    'Destiny Udogie': {'age': 22, 'nationality': 'Italy'},
    'Pedro Porro': {'age': 25, 'nationality': 'Spain'},
    'Alisson Becker': {'age': 31, 'nationality': 'Brazil'},
    'Ederson Moraes': {'age': 31, 'nationality': 'Brazil'},
    'Aaron Ramsdale': {'age': 26, 'nationality': 'England'},
    'David Raya Martín': {'age': 29, 'nationality': 'Spain'},
    'Jordan Pickford': {'age': 30, 'nationality': 'England'},
    'Nick Pope': {'age': 32, 'nationality': 'England'},
}

def populate_from_csv():
    """Load xG, xA and other stats from ranked_players.csv"""
    try:
        df = pd.read_csv('ranked_players.csv')
        logging.info(f"Loaded CSV with {len(df)} rows")
        
        updated_count = 0
        
        with app.app_context():
            for _, row in df.iterrows():
                player_name = row['name']
                
                # Find player in database
                player = Player.query.filter_by(name=player_name).first()
                if not player:
                    continue
                
                # Update xG and xA if available in CSV
                if pd.notna(row.get('xG')):
                    player.expected_goals = float(row['xG'])
                    
                if pd.notna(row.get('xA')):
                    player.expected_assists = float(row['xA'])
                
                # Update other stats from CSV
                if pd.notna(row.get('goals')):
                    player.goals_scored = int(row['goals'])
                    
                if pd.notna(row.get('assists')):
                    player.assists = int(row['assists'])
                    
                if pd.notna(row.get('market_value')) and row['market_value'] != 'Not disclosed':
                    try:
                        player.market_value = float(row['market_value'])
                    except (ValueError, TypeError):
                        pass
                
                # Add age and nationality from our data
                if player_name in PLAYER_DATA:
                    player.age = PLAYER_DATA[player_name]['age']
                    player.nationality = PLAYER_DATA[player_name]['nationality']
                    
                updated_count += 1
                
            db.session.commit()
            logging.info(f"Updated {updated_count} players with CSV data")
            
    except Exception as e:
        logging.error(f"Error updating from CSV: {e}")

def populate_missing_data():
    """Add age and nationality for players not in CSV"""
    with app.app_context():
        updated_count = 0
        
        for player_name, data in PLAYER_DATA.items():
            # Try both exact match and partial match
            player = Player.query.filter_by(name=player_name).first()
            if not player:
                # Try partial match for names like "Bruno Borges Fernandes" vs "Bruno Fernandes"
                player = Player.query.filter(Player.name.contains(player_name.split()[0])).first()
                
            if player:
                if not player.age:
                    player.age = data['age']
                if not player.nationality:
                    player.nationality = data['nationality']
                updated_count += 1
                
        db.session.commit()
        logging.info(f"Updated {updated_count} players with age/nationality data")

if __name__ == '__main__':
    logging.info("Starting player data population...")
    populate_from_csv()
    populate_missing_data()
    logging.info("Player data population complete!")