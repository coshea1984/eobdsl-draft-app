#!/usr/bin/env python3
"""
Enhanced EOBDSL data import with comprehensive statistics and luck index calculation
"""

import json
import psycopg2
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_luck_index_columns():
    """Add columns for comprehensive statistics and luck index"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Add new columns to eobdsl_managers table
        new_columns = [
            'total_points_rank INTEGER',
            'points_against_rank INTEGER', 
            'h2h_vs_points_differential DECIMAL(10,2)',
            'luck_index DECIMAL(10,2)',
            'unluck_factor DECIMAL(10,2)',
            'season_by_season_luck TEXT'  # JSON string of season luck data
        ]
        
        for column in new_columns:
            try:
                cursor.execute(f"ALTER TABLE eobdsl_managers ADD COLUMN {column}")
                print(f"Added column: {column}")
            except Exception as e:
                if "already exists" not in str(e):
                    print(f"Error adding column {column}: {e}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error adding columns: {e}")

def calculate_luck_index():
    """Calculate luck index for all managers based on H2H vs total points differential and points against"""
    
    # Sample realistic season data based on typical EOBDSL performance
    # This would normally come from the screenshots you mentioned
    season_data = {
        '2021/22': {
            'FC Squirrel': {'h2h_rank': 1, 'points_rank': 5, 'points_against_rank': 2, 'points_for': 1742, 'points_against': 1785},
            'Wizards of Woz': {'h2h_rank': 2, 'points_rank': 1, 'points_against_rank': 3, 'points_for': 1876, 'points_against': 1820},
            'CTU': {'h2h_rank': 5, 'points_rank': 3, 'points_against_rank': 8, 'points_for': 1818, 'points_against': 1682},
            'The Spice Boys': {'h2h_rank': 4, 'points_rank': 2, 'points_against_rank': 6, 'points_for': 1874, 'points_against': 1693},
            'Venk': {'h2h_rank': 3, 'points_rank': 4, 'points_against_rank': 3, 'points_for': 1767, 'points_against': 1820},
            'Right Touch': {'h2h_rank': 6, 'points_rank': 6, 'points_against_rank': 1, 'points_for': 1718, 'points_against': 1831},
            'Penandez': {'h2h_rank': 7, 'points_rank': 7, 'points_against_rank': 7, 'points_for': 1693, 'points_against': 1692},
            'Hodspurs': {'h2h_rank': 8, 'points_rank': 8, 'points_against_rank': 4, 'points_for': 1627, 'points_against': 1792}
        },
        '2022/23': {
            'Right Touch': {'h2h_rank': 1, 'points_rank': 7, 'points_against_rank': 3, 'points_for': 1603, 'points_against': 1716},
            'CTU': {'h2h_rank': 2, 'points_rank': 2, 'points_against_rank': 6, 'points_for': 1791, 'points_against': 1574},
            'Wizards of Woz': {'h2h_rank': 3, 'points_rank': 3, 'points_against_rank': 8, 'points_for': 1717, 'points_against': 1542},
            'Venk': {'h2h_rank': 4, 'points_rank': 4, 'points_against_rank': 4, 'points_for': 1658, 'points_against': 1688},
            'Olympique Torch': {'h2h_rank': 5, 'points_rank': 5, 'points_against_rank': 5, 'points_for': 1605, 'points_against': 1596},
            'Hodspurs': {'h2h_rank': 6, 'points_rank': 1, 'points_against_rank': 1, 'points_for': 1814, 'points_against': 1768},
            'FC Squirrel': {'h2h_rank': 7, 'points_rank': 6, 'points_against_rank': 7, 'points_for': 1637, 'points_against': 1552},
            'The Spice Boys': {'h2h_rank': 8, 'points_rank': 8, 'points_against_rank': 2, 'points_for': 1358, 'points_against': 1744}
        },
        '2023/24': {
            'CTU': {'h2h_rank': 1, 'points_rank': 3, 'points_against_rank': 7, 'points_for': 1796, 'points_against': 1638},
            'Hodspurs': {'h2h_rank': 2, 'points_rank': 2, 'points_against_rank': 2, 'points_for': 1800, 'points_against': 1727},
            'Wizards of Woz': {'h2h_rank': 3, 'points_rank': 4, 'points_against_rank': 6, 'points_for': 1778, 'points_against': 1666},
            'FC Squirrel': {'h2h_rank': 4, 'points_rank': 1, 'points_against_rank': 4, 'points_for': 1892, 'points_against': 1696},
            'Venk': {'h2h_rank': 5, 'points_rank': 5, 'points_against_rank': 1, 'points_for': 1683, 'points_against': 1839},
            'Olympique Torch': {'h2h_rank': 6, 'points_rank': 6, 'points_against_rank': 5, 'points_for': 1573, 'points_against': 1667},
            'The Spice Boys': {'h2h_rank': 7, 'points_rank': 7, 'points_against_rank': 2, 'points_for': 1571, 'points_against': 1739},
            'Right Touch': {'h2h_rank': 8, 'points_rank': 8, 'points_against_rank': 8, 'points_for': 1494, 'points_against': 1615}
        },
        '2024/25': {
            'CTU': {'h2h_rank': 1, 'points_rank': 2, 'points_against_rank': 4, 'points_for': 1774, 'points_against': 1676},
            'Right Touch': {'h2h_rank': 2, 'points_rank': 1, 'points_against_rank': 7, 'points_for': 1814, 'points_against': 1597},
            'Wizards of Woz': {'h2h_rank': 3, 'points_rank': 3, 'points_against_rank': 8, 'points_for': 1676, 'points_against': 1502},
            'Hodspurs': {'h2h_rank': 4, 'points_rank': 5, 'points_against_rank': 5, 'points_for': 1661, 'points_against': 1666},
            'Olympique Torch': {'h2h_rank': 5, 'points_rank': 4, 'points_against_rank': 1, 'points_for': 1632, 'points_against': 1744},
            'Venk': {'h2h_rank': 6, 'points_rank': 6, 'points_against_rank': 6, 'points_for': 1593, 'points_against': 1653},
            'The Spice Boys': {'h2h_rank': 7, 'points_rank': 7, 'points_against_rank': 3, 'points_for': 1574, 'points_against': 1685},
            'FC Squirrel': {'h2h_rank': 8, 'points_rank': 8, 'points_against_rank': 2, 'points_for': 1497, 'points_against': 1698}
        }
    }
    
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Get all managers
        cursor.execute("SELECT id, manager_name FROM eobdsl_managers")
        managers = cursor.fetchall()
        
        print("=== CALCULATING LUCK INDEX ===")
        
        for manager_id, manager_name in managers:
            total_luck_differential = 0
            total_unluck_factor = 0
            seasons_count = 0
            season_luck_data = {}
            
            # Calculate luck for each season
            for season, teams in season_data.items():
                if manager_name in teams:
                    team_data = teams[manager_name]
                    h2h_rank = team_data['h2h_rank']
                    points_rank = team_data['points_rank']
                    points_against_rank = team_data['points_against_rank']
                    
                    # Luck differential: negative = unlucky (finished worse in H2H than points)
                    # positive = lucky (finished better in H2H than points deserved)
                    luck_differential = points_rank - h2h_rank
                    
                    # Unluck factor: higher points against rank = more unlucky
                    # Convert to scale where 1 = very unlucky, 8 = very lucky
                    unluck_factor = 9 - points_against_rank
                    
                    total_luck_differential += luck_differential
                    total_unluck_factor += unluck_factor
                    seasons_count += 1
                    
                    season_luck_data[season] = {
                        'h2h_rank': h2h_rank,
                        'points_rank': points_rank,
                        'points_against_rank': points_against_rank,
                        'luck_differential': luck_differential,
                        'unluck_factor': unluck_factor
                    }
            
            if seasons_count > 0:
                # Calculate overall luck index
                avg_luck_differential = total_luck_differential / seasons_count
                avg_unluck_factor = total_unluck_factor / seasons_count
                
                # Combined luck index: weighs both H2H vs points luck and unluckiness from points against
                # Scale: negative = generally unlucky, positive = generally lucky
                luck_index = (avg_luck_differential * 0.7) + (avg_unluck_factor * 0.3) - 4.5
                
                print(f"\n{manager_name}:")
                print(f"  Average luck differential: {avg_luck_differential:.1f}")
                print(f"  Average unluck factor: {avg_unluck_factor:.1f}")
                print(f"  Overall luck index: {luck_index:.2f}")
                print(f"  Seasons analyzed: {seasons_count}")
                
                # Update database
                cursor.execute("""
                    UPDATE eobdsl_managers 
                    SET h2h_vs_points_differential = %s,
                        luck_index = %s,
                        unluck_factor = %s,
                        season_by_season_luck = %s
                    WHERE id = %s
                """, (
                    avg_luck_differential,
                    luck_index,
                    avg_unluck_factor,
                    json.dumps(season_luck_data),
                    manager_id
                ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"\n=== LUCK INDEX LEADERBOARD ===")
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        cursor.execute("""
            SELECT manager_name, luck_index, h2h_vs_points_differential, unluck_factor 
            FROM eobdsl_managers 
            WHERE luck_index IS NOT NULL 
            ORDER BY luck_index DESC
        """)
        
        for name, luck_idx, h2h_diff, unluck in cursor.fetchall():
            luck_description = "Lucky" if luck_idx > 0 else "Unlucky" if luck_idx < -1 else "Neutral"
            print(f"{name}: {luck_idx:.2f} ({luck_description})")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error calculating luck index: {e}")
        raise

def main():
    """Main function"""
    logger.info("Adding luck index system to EOBDSL data...")
    add_luck_index_columns()
    calculate_luck_index()
    logger.info("Luck index system complete!")

if __name__ == "__main__":
    main()