#!/usr/bin/env python3
"""
Final championship correction with accurate data from CSV
"""

import psycopg2
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def final_championship_fix():
    """Apply final championship corrections based on user feedback and CSV analysis"""
    
    # CORRECT championship sequence based on user feedback:
    # "Titles went : O Torch, [avg team], Spice, LA Sq, LA Sq, CTU"
    # This means: Olympique Torch, then Spice Boys, then FC Squirrel (LA Sq), then FC Squirrel again, then CTU
    
    correct_season_winners = {
        '2020/21': 'Olympique Torch',    # 1st championship 
        '2021/22': 'The Spice Boys',     # 2nd championship
        '2022/23': 'FC Squirrel',        # 3rd championship (1st for FC Squirrel)
        '2023/24': 'FC Squirrel',        # 4th championship (2nd for FC Squirrel)  
        '2024/25': 'CTU'                 # 5th championship
    }
    
    # Calculate total championships
    championship_counts = {
        'FC Squirrel': 2,        # 2022/23, 2023/24
        'Olympique Torch': 1,    # 2020/21
        'The Spice Boys': 1,     # 2021/22
        'CTU': 1,                # 2024/25
        'Wizards of Woz': 0,     # No championships
        'Hodspurs': 0,           # No championships
        'Right Touch': 0,        # No championships
        'Venk': 0,               # No championships
        'Penandez': 0            # No championships
    }
    
    # Accurate H2H positions from CSV (H2H Position columns)
    accurate_positions = {
        'CTU': {'2020/21': 3, '2021/22': 2, '2022/23': 2, '2023/24': 2, '2024/25': 1},
        'Wizards of Woz': {'2020/21': 2, '2021/22': 4, '2022/23': 3, '2023/24': 3, '2024/25': 3},
        'FC Squirrel': {'2020/21': 5, '2021/22': 3, '2022/23': 1, '2023/24': 1, '2024/25': 7},
        'Right Touch': {'2020/21': 7, '2021/22': 6, '2022/23': 7, '2023/24': 5, '2024/25': 2},
        'Olympique Torch': {'2020/21': 1, '2021/22': 7, '2022/23': 5, '2023/24': 6, '2024/25': 4},
        'Hodspurs': {'2020/21': 4, '2021/22': 8, '2022/23': 6, '2023/24': 4, '2024/25': 6},
        'The Spice Boys': {'2020/21': 6, '2021/22': 1, '2022/23': 8, '2023/24': 7, '2024/25': 5},
        'Venk': {'2021/22': 5, '2022/23': 4, '2023/24': 8, '2024/25': 8},  # Started in 2021/22
        'Penandez': {'2020/21': 3, '2021/22': 7}  # Only played 2 seasons
    }
    
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing data
        cursor.execute("DELETE FROM eobdsl_season_history")
        cursor.execute("DELETE FROM eobdsl_managers")
        
        print("=== FINAL CHAMPIONSHIP CORRECTION ===")
        print("Championship sequence: Olympique Torch → The Spice Boys → FC Squirrel → FC Squirrel → CTU")
        
        # Insert each manager with correct data
        for manager_name, positions in accurate_positions.items():
            seasons_played = len(positions)
            all_positions = list(positions.values())
            average_position = sum(all_positions) / len(all_positions) if all_positions else None
            best_finish = min(all_positions) if all_positions else None
            worst_finish = max(all_positions) if all_positions else None
            championships = championship_counts.get(manager_name, 0)
            top_3_finishes = sum(1 for pos in all_positions if pos <= 3)
            current_position = positions.get('2024/25', None)
            
            # Estimate games (38 per season)
            total_games = seasons_played * 38
            
            print(f"\n{manager_name}:")
            print(f"  Championships: {championships}")
            print(f"  Seasons: {positions}")
            print(f"  Best finish: #{best_finish}, Average: {average_position:.1f}")
            
            # Insert manager
            cursor.execute("""
                INSERT INTO eobdsl_managers (
                    manager_name, seasons_played, total_games, total_wins, total_draws,
                    total_losses, total_points, total_points_for, total_points_against,
                    goal_difference, avg_points_per_game, avg_points_for, avg_points_against,
                    current_season_position, average_position, best_season_finish,
                    worst_season_finish, championships, top_3_finishes
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                manager_name, seasons_played, total_games, 0, 0, 0, 0, 0, 0, 0,
                0.0, 0.0, 0.0, current_position, average_position, best_finish,
                worst_finish, championships, top_3_finishes
            ))
            
            manager_id = cursor.fetchone()[0]
            
            # Insert season history
            for season, position in positions.items():
                cursor.execute("""
                    INSERT INTO eobdsl_season_history (manager_id, season, position)
                    VALUES (%s, %s, %s)
                """, (manager_id, season, position))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"\n=== FINAL CHAMPIONSHIP STANDINGS ===")
        sorted_champions = sorted(championship_counts.items(), key=lambda x: x[1], reverse=True)
        for manager, titles in sorted_champions:
            if titles > 0:
                print(f"🏆 {manager}: {titles} championship{'s' if titles != 1 else ''}")
            else:
                print(f"   {manager}: {titles} championships")
        
        logger.info("Final championship correction completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in final championship correction: {e}")
        raise

def main():
    """Main function"""
    logger.info("Starting final championship correction...")
    final_championship_fix()

if __name__ == "__main__":
    main()