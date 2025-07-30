#!/usr/bin/env python3
"""
Import European players from understat data into the database
"""

import pandas as pd
from app import app, db
from models import Player, Team
import logging

logging.basicConfig(level=logging.INFO)

def import_european_players():
    """Import European players from CSV into database"""
    
    with app.app_context():
        try:
            # Load the combined European dataset
            df = pd.read_csv('understat_combined_european.csv')
            logging.info(f"Loading {len(df)} European players from CSV")
            
            # League mapping for display names
            league_mapping = {
                'bundesliga': 'Bundesliga',
                'la': 'La Liga', 
                'ligue': 'Ligue 1',
                'serie': 'Serie A'
            }
            
            imported_count = 0
            
            for _, row in df.iterrows():
                # Check if player already exists
                player_name = str(row['player_name'])
                league_name = league_mapping.get(str(row['league']), str(row['league']))
                existing_player = Player.query.filter_by(
                    name=player_name, 
                    league=league_name
                ).first()
                
                if existing_player:
                    continue  # Skip if already exists
                
                # Create or get team
                team_name = str(row['team'])
                team = Team.query.filter_by(name=team_name).first()
                if not team:
                    team = Team(name=team_name)
                    db.session.add(team)
                    db.session.flush()  # Get the ID
                
                # Map position - default to MID if not specified
                position = 'MID'  # Default for European players
                
                # Create player record with safe conversions
                goals = int(row.get('goals', 0) or 0)
                assists = int(row.get('assists', 0) or 0)
                minutes = int(row.get('time', 0) or 0)
                
                player = Player(
                    name=player_name,
                    position=position,
                    team_id=team.id,
                    league=league_name,
                    season='2023-24',  # European data is from 2023 season
                    goals_scored=goals,
                    assists=assists,
                    minutes=minutes,
                    total_points=0,  # European leagues don't use FPL points
                    fpl_price=0.0,   # Not applicable for European players
                    injury_status='Available'
                )
                
                db.session.add(player)
                imported_count += 1
                
                if imported_count % 100 == 0:
                    logging.info(f"Imported {imported_count} players...")
            
            # Commit all changes
            db.session.commit()
            logging.info(f"✅ Successfully imported {imported_count} European players")
            
            # Verify import
            total_players = Player.query.count()
            european_players = Player.query.filter(Player.league != 'Premier League').count()
            logging.info(f"Database now contains {total_players} total players ({european_players} European)")
            
            return True
            
        except Exception as e:
            logging.error(f"❌ Error importing European players: {e}")
            db.session.rollback()
            return False

if __name__ == "__main__":
    success = import_european_players()
    if success:
        print("🏆 European player import completed successfully!")
    else:
        print("💥 European player import failed!")