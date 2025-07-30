#!/usr/bin/env python3
"""
Extract exact season-by-season positions from screenshots
"""

import psycopg2
import os
import json
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_season_history():
    """Extract exact finishing positions from each screenshot"""
    
    # EXACT data from screenshots - H2H finishing positions
    season_positions = {
        '2020/21': {
            'Wizards of Woz': 1,      # 64 pts (1st) - CHAMPION
            'FC Hodspurs': 2,         # 56 pts (2nd) 
            'Penandez': 3,            # 65 pts (3rd) - note: Penandez = Olympique Torch
            'Average Team': 4,        # 66 pts (4th) - skip this
            'CTU': 5,                 # 61 pts (5th)
            'The Spice Boys': 6,      # 49 pts (6th)
            'Right Touch': 7,         # 40 pts (7th)
            'LA Squirrels': 8         # 51 pts (8th) - LA Squirrels = FC Squirrel
        },
        '2021/22': {
            'Wizards of Woz': 1,      # 55 pts (1st) - CHAMPION (back-to-back)
            'The Spice Boys': 2,      # 72 pts (2nd)
            'CTU': 3,                 # 70 pts (3rd)
            'Venk': 4,                # 54 pts (4th)
            'Team Squirrel': 5,       # 57 pts (5th) - Team Squirrel = FC Squirrel
            'Right Touch': 6,         # 54 pts (6th)
            'Penandez': 7,            # 46 pts (7th) - Penandez = Olympique Torch
            'FC Hodspurs': 8          # 46 pts (8th)
        },
        '2022/23': {
            'FC Hodspurs': 1,         # 53 pts (1st) - CHAMPION
            'CTU': 2,                 # 67 pts (2nd)
            'Wizards of Woz': 3,      # 67 pts (3rd)
            'Venk': 4,                # 55 pts (4th)
            'FC Squirrel': 5,         # 70 pts (5th)
            'Olympique Torch': 6,     # 54 pts (6th)
            'Right Touch': 7,         # 49 pts (7th)
            'The Spice Boys': 8       # 33 pts (8th)
        },
        '2023/24': {
            'FC Squirrel': 1,         # 73 pts (1st) - CHAMPION
            'FC Hodspurs': 2,         # 63 pts (2nd)
            'CTU': 3,                 # 69 pts (3rd)
            'Wizards of Woz': 4,      # 64 pts (4th)
            'Venk': 5,                # 42 pts (5th)
            'Olympique Torch': 6,     # 46 pts (6th)
            'The Spice Boys': 7,      # 43 pts (7th)
            'Right Touch': 8          # 54 pts (8th)
        },
        '2024/25': {
            'Right Touch': 1,         # 73 pts (1st) - CHAMPION (current)
            'CTU': 2,                 # 75 pts (2nd)
            'Wizards of Woz': 3,      # 66 pts (3rd)
            'FC Hodspurs': 4,         # 46 pts (4th)
            'Olympique Torch': 5,     # 54 pts (5th)
            'Venk': 6,                # 43 pts (6th)
            'The Spice Boys': 7,      # 51 pts (7th)
            'FC Squirrel': 8          # 45 pts (8th)
        }
    }
    
    # Normalize team names
    name_mapping = {
        'LA Squirrels': 'FC Squirrel',
        'Team Squirrel': 'FC Squirrel', 
        'Penandez': 'Olympique Torch',
        'FC Hodspurs': 'Hodspurs',
        'Average Team': None  # Skip
    }
    
    print("=== EXACT SEASON-BY-SEASON FINISHING POSITIONS FROM SCREENSHOTS ===")
    
    # Show championship sequence
    champions_by_season = {}
    for season, positions in season_positions.items():
        champion = next((team for team, pos in positions.items() if pos == 1), None)
        if champion and champion != 'Average Team':
            normalized_champ = name_mapping.get(champion, champion)
            champions_by_season[season] = normalized_champ
            print(f"{season}: {normalized_champ} 🏆")
    
    print("\n=== MANAGER SEASON HISTORY ===")
    
    # Consolidate by manager
    manager_history = {}
    for season, positions in season_positions.items():
        for team, position in positions.items():
            if team == 'Average Team':
                continue
                
            normalized_name = name_mapping.get(team, team)
            if normalized_name not in manager_history:
                manager_history[normalized_name] = {}
            manager_history[normalized_name][season] = position
    
    # Show each manager's history
    for manager in sorted(manager_history.keys()):
        history = manager_history[manager]
        season_list = []
        for season in ['2020/21', '2021/22', '2022/23', '2023/24', '2024/25']:
            if season in history:
                pos = history[season]
                if pos == 1:
                    season_list.append(f"{season}: {pos}st 🏆")
                elif pos == 2:
                    season_list.append(f"{season}: {pos}nd")
                elif pos == 3:
                    season_list.append(f"{season}: {pos}rd")
                else:
                    season_list.append(f"{season}: {pos}th")
        
        avg_pos = sum(history.values()) / len(history.values())
        championships = sum(1 for pos in history.values() if pos == 1)
        
        print(f"\n{manager} (Avg: {avg_pos:.1f}, Championships: {championships}):")
        for season_info in season_list:
            print(f"  {season_info}")
    
    # Update database
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing season history
        cursor.execute("DELETE FROM eobdsl_season_history")
        
        print(f"\n=== UPDATING DATABASE WITH EXACT POSITIONS ===")
        
        # Insert correct season history
        for manager_name, seasons in manager_history.items():
            # Get manager ID
            cursor.execute("SELECT id FROM eobdsl_managers WHERE manager_name = %s", (manager_name,))
            result = cursor.fetchone()
            if not result:
                print(f"Warning: Manager {manager_name} not found in database")
                continue
                
            manager_id = result[0]
            
            for season, position in seasons.items():
                cursor.execute("""
                    INSERT INTO eobdsl_season_history (manager_id, season, position)
                    VALUES (%s, %s, %s)
                """, (manager_id, season, position))
                print(f"  {manager_name} - {season}: {position}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("Season history updated successfully with exact screenshot data!")
        
    except Exception as e:
        logger.error(f"Error updating season history: {e}")
        raise

def main():
    """Main function"""
    logger.info("Fixing season history from screenshots...")
    fix_season_history()

if __name__ == "__main__":
    main()