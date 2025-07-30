#!/usr/bin/env python3
"""
Import updated EOBDSL data with accurate historical finishing positions
"""

import pandas as pd
import psycopg2
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def extract_accurate_positions():
    """Extract accurate H2H positions from the updated CSV"""
    
    # Read the accurate CSV data
    df = pd.read_csv('attached_assets/Hall of Fame-Table 1_1753902677697.csv')
    
    # The H2H positions are in the rightmost section
    # Looking at the structure: columns 26-30 are the H2H positions for 20/21-24/25
    position_data = {}
    
    # Find the "All Time" section which contains the consolidated data
    all_time_start = None
    for idx, row in df.iterrows():
        if 'All Time' in str(row.iloc[11]):  # Column 11 should contain "All Time"
            all_time_start = idx
            break
    
    if all_time_start is None:
        raise ValueError("Could not find 'All Time' section in CSV")
    
    print(f"Found All Time section starting at row {all_time_start}")
    
    # Process each manager in the All Time section
    for idx in range(all_time_start, len(df)):
        row = df.iloc[idx]
        
        # Manager name is in column 11
        manager_name = str(row.iloc[11]).strip()
        
        # Skip non-manager rows
        if (pd.isna(manager_name) or 
            manager_name == '' or 
            'All Time' in manager_name or
            'H2H League' in manager_name or
            'Highest Points' in manager_name or
            'Lowest Points' in manager_name or
            manager_name == 'nan'):
            continue
        
        # Extract H2H positions from columns 25-29 (20/21 through 24/25)
        positions = {}
        season_columns = [25, 26, 27, 28, 29]  # Columns for 20/21, 21/22, 22/23, 23/24, 24/25
        seasons = ['2020/21', '2021/22', '2022/23', '2023/24', '2024/25']
        
        for i, col in enumerate(season_columns):
            pos_val = row.iloc[col] if col < len(row) else None
            if pd.notna(pos_val) and str(pos_val).strip() != 'N/A' and str(pos_val).strip() != '':
                try:
                    positions[seasons[i]] = int(float(pos_val))
                except (ValueError, TypeError):
                    pass
        
        if positions:  # Only include managers with position data
            position_data[manager_name] = positions
            print(f"{manager_name}: {positions}")
    
    return position_data

def normalize_team_name(name):
    """Normalize team names to current standards"""
    name = name.strip()
    
    # Team name mappings
    if name in ['Much Edu About Nothing', 'CTU']:
        return 'CTU'
    elif 'squirrel' in name.lower() or 'Squirrel' in name:
        return 'FC Squirrel'
    elif 'torch' in name.lower() or 'Olympic' in name:
        return 'Olympique Torch'
    elif 'hodspurs' in name.lower():
        return 'Hodspurs'
    elif name == 'The Spice Boys':
        return 'The Spice Boys'
    elif name == 'Right Touch':
        return 'Right Touch'
    elif name == 'Wizards of Woz':
        return 'Wizards of Woz'
    elif name == 'Venk':
        return 'Venk'
    elif name == 'Penandez':
        return 'Penandez'
    elif name == 'Average Team':
        return None  # Skip this as it's just statistical
    
    return name

def calculate_championships(position_data):
    """Calculate championships based on position 1 finishes"""
    championships = {}
    
    # Count position 1 finishes for each manager
    for manager, positions in position_data.items():
        normalized_name = normalize_team_name(manager)
        if normalized_name is None:
            continue
            
        if normalized_name not in championships:
            championships[normalized_name] = 0
            
        for season, position in positions.items():
            if position == 1:
                championships[normalized_name] += 1
    
    return championships

def import_accurate_data():
    """Import data with accurate positions"""
    try:
        # Extract position data
        position_data = extract_accurate_positions()
        
        # Calculate championships
        championships = calculate_championships(position_data)
        
        print(f"\n=== CHAMPIONSHIP SUMMARY ===")
        for manager, titles in sorted(championships.items(), key=lambda x: x[1], reverse=True):
            print(f"{manager}: {titles} championships")
        
        # Clear and rebuild database
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM eobdsl_season_history")
        cursor.execute("DELETE FROM eobdsl_managers")
        
        # Insert managers with accurate data
        for manager_name, positions in position_data.items():
            normalized_name = normalize_team_name(manager_name)
            if normalized_name is None:
                continue
            
            # Calculate stats
            seasons_played = len(positions)
            all_positions = list(positions.values())
            average_position = sum(all_positions) / len(all_positions) if all_positions else None
            best_finish = min(all_positions) if all_positions else None
            worst_finish = max(all_positions) if all_positions else None
            manager_championships = championships.get(normalized_name, 0)
            top_3_finishes = sum(1 for pos in all_positions if pos <= 3)
            current_position = positions.get('2024/25', None)
            
            # Placeholder stats (we don't have game-level data from this CSV)
            total_games = seasons_played * 38  # Standard season length
            
            print(f"\nInserting {normalized_name}:")
            print(f"  Seasons: {seasons_played}, Championships: {manager_championships}")
            print(f"  Positions: {positions}")
            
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
                normalized_name, seasons_played, total_games, 0, 0, 0, 0, 0, 0, 0,
                0.0, 0.0, 0.0, current_position, average_position, best_finish,
                worst_finish, manager_championships, top_3_finishes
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
        
        logger.info("Accurate EOBDSL data import completed!")
        
        # Show final championship standings
        print(f"\n=== FINAL STANDINGS ===")
        sorted_champs = sorted(championships.items(), key=lambda x: x[1], reverse=True)
        for manager, titles in sorted_champs:
            print(f"{manager}: {titles} championships")
        
    except Exception as e:
        logger.error(f"Error importing accurate data: {e}")
        raise

def main():
    """Main function"""
    logger.info("Starting accurate EOBDSL data import...")
    import_accurate_data()

if __name__ == "__main__":
    main()