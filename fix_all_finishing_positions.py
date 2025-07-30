#!/usr/bin/env python3
"""
Fix ALL finishing positions 2-8 with the absolutely accurate data provided by user
"""

import psycopg2
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_all_positions():
    """Fix all finishing positions with the absolutely accurate data"""
    
    # Absolutely accurate finishing orders as provided by user
    # Note: LA Squirrels = FC Squirrel in our database
    season_positions = {
        '2020/21': {
            # Skip position 1 (Average Team - not a real manager)
            'Olympique Torch': 2,     # 65 pts (was "Olympic Torch")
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
            'The Spice Boys': 8       # 33 pts
        },
        '2023/24': {
            'FC Squirrel': 1,         # 73 pts - CHAMPION (was "Squirrels")
            'CTU': 2,                 # 69 pts
            'Wizards of Woz': 3,      # 64 pts (was "Wizards")
            'Hodspurs': 4,            # 63 pts
            'Right Touch': 5,         # 54 pts
            'Olympique Torch': 6,     # 46 pts (was "O Torch")
            'The Spice Boys': 7,      # 43 pts
            'Venk': 8                 # 42 pts
        },
        '2024/25': {
            'CTU': 1,                 # 75 pts - CHAMPION
            'Right Touch': 2,         # 73 pts
            'Wizards of Woz': 3,      # 66 pts (was "Wizards")
            'Olympique Torch': 4,     # 54 pts (was "O Torch")
            'The Spice Boys': 5,      # 51 pts
            'Hodspurs': 6,            # 46 pts
            'FC Squirrel': 7,         # 45 pts (was "Squirrels")
            'Venk': 8                 # 43 pts
        }
    }
    
    print("=== FIXING ALL FINISHING POSITIONS (2-8) ===")
    
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing season history
        cursor.execute("DELETE FROM eobdsl_season_history")
        
        print(f"\n=== INSERTING CORRECT POSITIONS FOR ALL PLACES ===")
        
        # Insert all correct positions
        for season, positions in season_positions.items():
            print(f"\n{season}:")
            
            for manager_name, position in positions.items():
                # Get manager ID
                cursor.execute("SELECT id FROM eobdsl_managers WHERE manager_name = %s", (manager_name,))
                result = cursor.fetchone()
                if not result:
                    print(f"  Warning: Manager {manager_name} not found in database")
                    continue
                    
                manager_id = result[0]
                
                # Insert season position
                cursor.execute("""
                    INSERT INTO eobdsl_season_history (manager_id, season, position)
                    VALUES (%s, %s, %s)
                """, (manager_id, season, position))
                
                pos_suffix = "st" if position == 1 else "nd" if position == 2 else "rd" if position == 3 else "th"
                champion_mark = " 🏆" if position == 1 else ""
                print(f"  {position}{pos_suffix}: {manager_name}{champion_mark}")
        
        # Update manager statistics based on new positions
        print(f"\n=== UPDATING MANAGER STATISTICS ===")
        
        # Get all managers
        cursor.execute("SELECT id, manager_name FROM eobdsl_managers")
        managers = cursor.fetchall()
        
        for manager_id, manager_name in managers:
            # Get all positions for this manager
            cursor.execute("""
                SELECT position FROM eobdsl_season_history 
                WHERE manager_id = %s 
                ORDER BY season
            """, (manager_id,))
            
            positions = [row[0] for row in cursor.fetchall()]
            
            if positions:
                avg_position = sum(positions) / len(positions)
                best_finish = min(positions)
                worst_finish = max(positions)
                championships = sum(1 for pos in positions if pos == 1)
                top_3_finishes = sum(1 for pos in positions if pos <= 3)
                seasons_played = len(positions)
                
                # Update manager record
                cursor.execute("""
                    UPDATE eobdsl_managers 
                    SET average_position = %s,
                        best_season_finish = %s,
                        worst_season_finish = %s,
                        championships = %s,
                        top_3_finishes = %s,
                        seasons_played = %s
                    WHERE id = %s
                """, (
                    avg_position, best_finish, worst_finish,
                    championships, top_3_finishes, seasons_played, manager_id
                ))
                
                print(f"  {manager_name}: Avg {avg_position:.1f}, Championships: {championships}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("All finishing positions fixed successfully!")
        
    except Exception as e:
        logger.error(f"Error fixing positions: {e}")
        raise

def main():
    """Main function"""
    logger.info("Starting position fix...")
    fix_all_positions()

if __name__ == "__main__":
    main()