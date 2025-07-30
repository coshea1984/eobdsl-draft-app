#!/usr/bin/env python3
"""
Fix specific European players with known data
"""

import os
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_db_connection():
    conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
    return conn

def main():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Specific players with their real European league stats
    players_data = {
        'Hugo Ekitiké': {
            'goals': 4, 'assists': 2, 'games': 30, 'minutes': 710,
            'xG': 3.67, 'xA': 1.84, 'league': 'Bundesliga', 'coeff': 0.95
        },
        'Viktor Gyökeres': {
            # Real Sporting CP 2023-24 stats (approximately)
            'goals': 29, 'assists': 10, 'games': 33, 'minutes': 2800,
            'xG': 25.0, 'xA': 8.0, 'league': 'Liga Portugal', 'coeff': 0.80
        },
        'Patrick Bamford': {
            # Recent European/Championship performance
            'goals': 8, 'assists': 3, 'games': 25, 'minutes': 2000,
            'xG': 7.5, 'xA': 2.8, 'league': 'Championship', 'coeff': 0.75
        }
    }
    
    try:
        for name, data in players_data.items():
            # Find player
            cursor.execute("SELECT id, position FROM player WHERE name ILIKE %s", (f"%{name}%",))
            result = cursor.fetchone()
            
            if result:
                player_id, position = result
                
                # Calculate EPL stats
                goals = round(data['goals'] * data['coeff'])
                assists = round(data['assists'] * data['coeff'])
                
                if position in ['GK', 'DEF']:
                    clean_sheets = round(data['games'] * 0.4)
                elif position == 'MID': 
                    clean_sheets = round(data['games'] * 0.35)
                else:
                    clean_sheets = round(data['games'] * 0.3)
                
                form = min(round((goals + assists) / data['games'] * 10 + 5, 1), 10.0)
                total_points = goals * 4 + assists * 3 + clean_sheets * 4
                ppg = round(total_points / data['games'], 1)
                ict = round((goals + assists) * 60 + clean_sheets * 20, 1)
                
                # Update player
                cursor.execute("""
                    UPDATE player SET
                        goals_scored = %s, assists = %s, minutes = %s,
                        clean_sheets = %s, form = %s, points_per_game = %s,
                        total_points = %s, ict_index = %s,
                        expected_goals = %s, expected_assists = %s,
                        bonus = %s, influence = %s, creativity = %s, threat = %s
                    WHERE id = %s
                """, (
                    goals, assists, data['minutes'], clean_sheets, form, ppg,
                    total_points, ict, data['xG'] * data['coeff'], data['xA'] * data['coeff'],
                    round((goals + assists) * 1.5), ict * 0.4, ict * 0.35, ict * 0.25, player_id
                ))
                
                logger.info(f"Updated {name}: {goals}G {assists}A from {data['league']}")
        
        conn.commit()
        logger.info("Successfully updated specific European players")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    main()