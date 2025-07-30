#!/usr/bin/env python3
"""
Fix championship tracking based on actual EOBDSL winners
"""

import psycopg2
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fix_championships():
    """Fix championship counts based on correct historical data"""
    
    # Correct championship data based on user feedback
    # Titles went: O Torch, FC Squirrel, FC Squirrel, The Spice Boys, CTU
    correct_champions = {
        'Olympique Torch': 1,      # 1 title
        'FC Squirrel': 2,          # 2 titles (LA Squirrels variations)
        'The Spice Boys': 1,       # 1 title  
        'CTU': 1,                  # 1 title
        'Wizards of Woz': 0,       # 0 titles (incorrectly assigned)
        'Hodspurs': 0,             # 0 titles (incorrectly assigned)
        'Right Touch': 0,          # 0 titles (incorrectly assigned)
        'Venk': 0,                 # 0 titles
        'Penandez': 0              # 0 titles
    }
    
    # Correct season winners based on championship sequence
    # O Torch, FC Squirrel, FC Squirrel, Spice Boys, CTU
    season_winners = {
        '2020/21': 'Olympique Torch',     # 1st championship
        '2021/22': 'FC Squirrel',         # 2nd championship (1st for FC Squirrel)
        '2022/23': 'FC Squirrel',         # 3rd championship (2nd for FC Squirrel)  
        '2023/24': 'The Spice Boys',      # 4th championship
        '2024/25': 'CTU'                  # 5th championship
    }
    
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        print("=== CORRECTING CHAMPIONSHIP DATA ===")
        
        # Update championship counts for each manager
        for manager_name, correct_titles in correct_champions.items():
            cursor.execute("""
                UPDATE eobdsl_managers 
                SET championships = %s
                WHERE manager_name = %s
            """, (correct_titles, manager_name))
            
            rows_affected = cursor.rowcount
            if rows_affected > 0:
                print(f"✓ {manager_name}: {correct_titles} championships")
            else:
                print(f"⚠ {manager_name}: Not found in database")
        
        # Update season positions to reflect correct winners (position 1)
        print(f"\n=== CORRECTING SEASON WINNERS ===")
        
        for season, winner in season_winners.items():
            # First, ensure the winner has position 1 for that season
            cursor.execute("""
                UPDATE eobdsl_season_history 
                SET position = 1 
                WHERE manager_id = (SELECT id FROM eobdsl_managers WHERE manager_name = %s)
                AND season = %s
            """, (winner, season))
            
            print(f"✓ {season}: {winner} (Champion)")
            
            # Update other managers' positions for that season if needed
            # (This would require more detailed position data which we don't have)
        
        # Recalculate top_3_finishes based on updated data
        cursor.execute("""
            UPDATE eobdsl_managers 
            SET top_3_finishes = (
                SELECT COUNT(*) 
                FROM eobdsl_season_history 
                WHERE manager_id = eobdsl_managers.id 
                AND position <= 3
            )
        """)
        
        # Recalculate best_season_finish
        cursor.execute("""
            UPDATE eobdsl_managers 
            SET best_season_finish = (
                SELECT MIN(position) 
                FROM eobdsl_season_history 
                WHERE manager_id = eobdsl_managers.id 
                AND position IS NOT NULL
            )
        """)
        
        conn.commit()
        
        # Show final championship standings
        cursor.execute("""
            SELECT manager_name, championships, top_3_finishes, best_season_finish
            FROM eobdsl_managers 
            ORDER BY championships DESC, best_season_finish ASC
        """)
        
        results = cursor.fetchall()
        
        print(f"\n=== FINAL CHAMPIONSHIP STANDINGS ===")
        for manager_name, championships, top_3s, best_finish in results:
            print(f"{manager_name}: {championships} titles, {top_3s} top-3 finishes, best: #{best_finish}")
        
        cursor.close()
        conn.close()
        
        logger.info("Championship correction completed successfully!")
        
    except Exception as e:
        logger.error(f"Error correcting championships: {e}")
        raise

def main():
    """Main function"""
    logger.info("Starting championship correction...")
    
    try:
        fix_championships()
        
    except Exception as e:
        logger.error(f"Championship correction failed: {e}")
        raise

if __name__ == "__main__":
    main()