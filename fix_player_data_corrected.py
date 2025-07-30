#!/usr/bin/env python3
"""
Fix missing player data using correct database columns
"""

import os
import pandas as pd
import logging
import psycopg2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_db_connection():
    """Get database connection"""
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        logger.error("DATABASE_URL not found")
        return None
    
    try:
        conn = psycopg2.connect(database_url)
        return conn
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return None

def load_european_data():
    """Load European league data"""
    if not os.path.exists('understat_combined_european.csv'):
        logger.error("European data file not found")
        return {}
    
    df = pd.read_csv('understat_combined_european.csv')
    european_data = {}
    
    for _, row in df.iterrows():
        player_name = str(row.get('player_name', '')).strip()
        if player_name:
            european_data[player_name.lower()] = {
                'goals': int(row.get('goals', 0)),
                'assists': int(row.get('assists', 0)),
                'games': int(row.get('games', 0)),
                'time': int(row.get('time', 0)),
                'xG': float(row.get('xG', 0)),
                'xA': float(row.get('xA', 0)),
                'yellow_cards': int(row.get('yellow_cards', 0)),
                'red_cards': int(row.get('red_cards', 0)),
                'league': str(row.get('league', 'Unknown'))
            }
    
    logger.info(f"Loaded {len(european_data)} players from European data")
    return european_data

def main():
    """Main update function"""
    conn = get_db_connection()
    if not conn:
        return
    
    european_data = load_european_data()
    if not european_data:
        return
    
    cursor = conn.cursor()
    updated_count = 0
    
    try:
        # Get players with missing/zero data
        cursor.execute("""
            SELECT id, name, position 
            FROM player 
            WHERE (total_points = 0 OR total_points IS NULL)
            AND (goals_scored = 0 OR goals_scored IS NULL)
            AND (assists = 0 OR assists IS NULL)
        """)
        
        players = cursor.fetchall()
        logger.info(f"Found {len(players)} players with missing data")
        
        coefficients = {
            'Bundesliga': 0.95,
            'Serie A': 0.90, 
            'La Liga': 0.95,
            'Ligue 1': 0.85
        }
        
        for player_id, name, position in players:
            name_lower = name.lower()
            
            # Find European data
            euro_stats = None
            
            # Direct match
            if name_lower in european_data:
                euro_stats = european_data[name_lower]
            else:
                # Partial match
                for euro_name, data in european_data.items():
                    if (name_lower in euro_name or euro_name in name_lower or
                        name_lower.replace(' ', '') == euro_name.replace(' ', '')):
                        euro_stats = data
                        logger.info(f"Partial match: {name} -> Found in {data['league']}")
                        break
            
            if euro_stats:
                league = euro_stats['league']
                coeff = coefficients.get(league, 0.85)
                
                goals = round(euro_stats['goals'] * coeff)
                assists = round(euro_stats['assists'] * coeff)
                games = euro_stats['games']
                minutes = euro_stats['time']
                
                # Position-based calculations
                if position in ['GK', 'DEF']:
                    clean_sheets = max(0, round(games * 0.4))
                elif position == 'MID':
                    clean_sheets = max(0, round(games * 0.35))
                else:
                    clean_sheets = max(0, round(games * 0.3))
                
                # Performance metrics
                if games > 0:
                    form = min(round((goals + assists) / games * 10 + 5, 1), 10.0)
                    ppg = round((goals * 4 + assists * 3 + clean_sheets * 4) / games, 1)
                    total_points = goals * 4 + assists * 3 + clean_sheets * 4
                    ict = round((goals + assists) * 50 + clean_sheets * 20, 1)
                else:
                    form = 5.0
                    ppg = 0.0
                    total_points = 0
                    ict = 0.0
                
                # Update player - using correct column names
                cursor.execute("""
                    UPDATE player SET
                        goals_scored = %s,
                        assists = %s,
                        minutes = %s,
                        clean_sheets = %s,
                        yellow_cards = %s,
                        red_cards = %s,
                        form = %s,
                        points_per_game = %s,
                        total_points = %s,
                        ict_index = %s,
                        expected_goals = %s,
                        expected_assists = %s,
                        bonus = %s,
                        influence = %s,
                        creativity = %s,
                        threat = %s
                    WHERE id = %s
                """, (
                    goals,
                    assists, 
                    minutes,
                    clean_sheets,
                    euro_stats['yellow_cards'],
                    euro_stats['red_cards'],
                    form,
                    ppg,
                    total_points,
                    ict,
                    euro_stats['xG'] * coeff,
                    euro_stats['xA'] * coeff,
                    max(0, round((goals + assists) * 1.5)),
                    ict * 0.4,   # influence
                    ict * 0.35,  # creativity  
                    ict * 0.25,  # threat
                    player_id
                ))
                
                updated_count += 1
                logger.info(f"Updated {name} ({position}): {goals}G {assists}A from {league} ({coeff} coeff)")
        
        conn.commit()
        logger.info(f"Successfully updated {updated_count} players with European data")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error updating players: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    main()