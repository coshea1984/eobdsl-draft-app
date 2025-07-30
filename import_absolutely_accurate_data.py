#!/usr/bin/env python3
"""
Import absolutely accurate EOBDSL data as provided by user
"""

import psycopg2
import os
import json
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def import_accurate_data():
    """Import the absolutely accurate finishing orders"""
    
    # Absolutely accurate finishing orders as provided by user
    season_positions = {
        '2020/21': {
            'Average Team': 1,        # Skip - not a real manager
            'Olympique Torch': 2,     # 65 pts
            'Wizards of Woz': 3,      # 64 pts
            'CTU': 4,                 # 61 pts
            'Hodspurs': 5,            # 56 pts
            'FC Squirrel': 6,         # 51 pts (was "Squirrels")
            'The Spice Boys': 7,      # 49 pts
            'Right Touch': 8          # 40 pts
        },
        '2021/22': {
            'The Spice Boys': 1,      # 72 pts - CHAMPION
            'CTU': 2,                 # 70 pts
            'FC Squirrel': 3,         # 57 pts (was "Squirrels")
            'Wizards of Woz': 4,      # 55 pts (was "Wizards")
            'Venk': 5,                # 54 pts
            'Right Touch': 6,         # 54 pts
            'Olympique Torch': 7,     # 46 pts (was "O Torch")
            'Hodspurs': 8             # 46 pts
        },
        '2022/23': {
            'FC Squirrel': 1,         # 70 pts - CHAMPION (was "Squirrels")
            'CTU': 2,                 # 67 pts
            'Wizards of Woz': 3,      # 67 pts (was "Wizards")
            'Olympique Torch': 4,     # 55 pts (was "O Torch")  
            'Venk': 5,                # 54 pts
            'Hodspurs': 6,            # 53 pts
            'Right Touch': 7,         # 49 pts
            'The Spice Boys': 8       # 33 pts (was "Spice Boys")
        },
        '2023/24': {
            'FC Squirrel': 1,         # 73 pts - CHAMPION (was "Squirrels")
            'CTU': 2,                 # 69 pts
            'Wizards of Woz': 3,      # 64 pts (was "Wizards")
            'Hodspurs': 4,            # 63 pts
            'Right Touch': 5,         # 54 pts
            'Olympique Torch': 6,     # 46 pts (was "O Torch")
            'The Spice Boys': 7,      # 43 pts (was "Spice Boys")
            'Venk': 8                 # 42 pts
        },
        '2024/25': {
            'CTU': 1,                 # 75 pts - CHAMPION
            'Right Touch': 2,         # 73 pts
            'Wizards of Woz': 3,      # 66 pts (was "Wizards")
            'Olympique Torch': 4,     # 54 pts (was "O Torch")
            'The Spice Boys': 5,      # 51 pts (was "Spice Boys")
            'Hodspurs': 6,            # 46 pts
            'FC Squirrel': 7,         # 45 pts (was "Squirrels")
            'Venk': 8                 # 43 pts
        }
    }
    
    # Calculate championships - position 1 = champion
    championships = {}
    season_winners = {}
    
    for season, positions in season_positions.items():
        champion = next((team for team, pos in positions.items() if pos == 1 and team != 'Average Team'), None)
        if champion:
            season_winners[season] = champion
            if champion not in championships:
                championships[champion] = 0
            championships[champion] += 1
    
    print("=== ABSOLUTELY ACCURATE CHAMPIONSHIP SEQUENCE ===")
    for season in sorted(season_winners.keys()):
        print(f"{season}: {season_winners[season]} 🏆")
    
    print(f"\n=== CHAMPIONSHIP TOTALS ===")
    sorted_champs = sorted(championships.items(), key=lambda x: x[1], reverse=True)
    for team, titles in sorted_champs:
        print(f"🏆 {team}: {titles} championship{'s' if titles != 1 else ''}")
    
    # Calculate comprehensive manager statistics
    manager_stats = {}
    
    for season, positions in season_positions.items():
        for team, position in positions.items():
            if team == 'Average Team':  # Skip non-real manager
                continue
                
            if team not in manager_stats:
                manager_stats[team] = {
                    'seasons': [],
                    'championships': championships.get(team, 0),
                    'positions': []
                }
            
            stats = manager_stats[team]
            stats['seasons'].append(season)
            stats['positions'].append(position)
    
    # Calculate derived statistics
    for name, stats in manager_stats.items():
        stats['seasons_played'] = len(stats['seasons'])
        stats['avg_position'] = sum(stats['positions']) / len(stats['positions'])
        stats['best_finish'] = min(stats['positions'])
        stats['worst_finish'] = max(stats['positions'])
        stats['top_3_finishes'] = sum(1 for pos in stats['positions'] if pos <= 3)
    
    # Update database
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing season history
        cursor.execute("DELETE FROM eobdsl_season_history")
        
        # Update manager championships
        for name, stats in manager_stats.items():
            cursor.execute("""
                UPDATE eobdsl_managers 
                SET championships = %s,
                    average_position = %s,
                    best_season_finish = %s,
                    worst_season_finish = %s,
                    top_3_finishes = %s
                WHERE manager_name = %s
            """, (
                stats['championships'],
                stats['avg_position'],
                stats['best_finish'],
                stats['worst_finish'],
                stats['top_3_finishes'],
                name
            ))
        
        print(f"\n=== IMPORTING ABSOLUTELY ACCURATE SEASON HISTORY ===")
        
        # Insert correct season history
        for name, stats in manager_stats.items():
            # Get manager ID
            cursor.execute("SELECT id FROM eobdsl_managers WHERE manager_name = %s", (name,))
            result = cursor.fetchone()
            if not result:
                print(f"Warning: Manager {name} not found in database")
                continue
                
            manager_id = result[0]
            
            print(f"\n{name} (Championships: {stats['championships']}, Avg: {stats['avg_position']:.1f}):")
            
            for i, season in enumerate(stats['seasons']):
                position = stats['positions'][i]
                cursor.execute("""
                    INSERT INTO eobdsl_season_history (manager_id, season, position)
                    VALUES (%s, %s, %s)
                """, (manager_id, season, position))
                
                pos_suffix = "st" if position == 1 else "nd" if position == 2 else "rd" if position == 3 else "th"
                champion_mark = " 🏆" if position == 1 else ""
                print(f"  {season}: {position}{pos_suffix}{champion_mark}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("Absolutely accurate data import completed successfully!")
        
    except Exception as e:
        logger.error(f"Error importing accurate data: {e}")
        raise

def main():
    """Main function"""
    logger.info("Starting absolutely accurate data import...")
    import_accurate_data()

if __name__ == "__main__":
    main()