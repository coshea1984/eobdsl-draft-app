#!/usr/bin/env python3
"""
Fix missing managers by manually reconstructing their data from season-by-season records
"""

import pandas as pd
import psycopg2
import os
import logging
from decimal import Decimal

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def safe_int(val, default=0):
    try:
        if pd.isna(val) or val == '' or str(val).strip() == '':
            return default
        return int(float(val))
    except (ValueError, TypeError):
        return default

def safe_float(val, default=0.0):
    try:
        if pd.isna(val) or val == '' or str(val).strip() == '':
            return default
        return float(val)
    except (ValueError, TypeError):
        return default

def extract_seasonal_data():
    """Extract season-by-season data from CSV to reconstruct missing managers"""
    df = pd.read_csv('attached_assets/Hall of Fame-Table 1_1753900969716.csv')
    
    # Define seasons and their starting rows (approximate)
    seasons = {
        '2020/21': (3, 12),   # rows 4-12 in CSV (0-indexed: 3-11)
        '2021/22': (13, 22),  # rows 14-22 
        '2022/23': (23, 32),  # rows 24-32
        '2023/24': (33, 42),  # rows 34-42  
        '2024/25': (43, 52)   # rows 44-52
    }
    
    all_seasonal_data = {}
    
    for season, (start_row, end_row) in seasons.items():
        print(f"\n=== {season} SEASON ===")
        season_data = {}
        
        for idx in range(start_row, min(end_row + 1, len(df))):
            row = df.iloc[idx]
            
            # Team name should be in column 0
            team_name = str(row.iloc[0]).strip()
            
            # Skip header rows and empty rows
            if (pd.isna(team_name) or 
                team_name == '' or 
                team_name.startswith('20') or  # Year headers like "2021/22"
                'Played' in team_name or
                'H2H League' in team_name or
                'Highest Points' in team_name or
                'Lowest Points' in team_name):
                continue
            
            # Extract season stats
            played = safe_int(row.iloc[1])
            won = safe_int(row.iloc[2])
            drawn = safe_int(row.iloc[3])
            lost = safe_int(row.iloc[4])
            points = safe_int(row.iloc[5])
            
            # Clean up points for/against (remove commas and quotes)
            pf_str = str(row.iloc[6]).replace(',', '').replace('"', '').strip()
            pa_str = str(row.iloc[7]).replace(',', '').replace('"', '').strip()
            points_for = safe_int(pf_str)
            points_against = safe_int(pa_str)
            goal_diff = safe_int(row.iloc[8])
            
            # Get position (rank)
            h2h_position = safe_int(row.iloc[9]) if not pd.isna(row.iloc[9]) else None
            
            if played > 0:  # Only include teams with actual games
                season_data[team_name] = {
                    'played': played,
                    'won': won, 
                    'drawn': drawn,
                    'lost': lost,
                    'points': points,
                    'points_for': points_for,
                    'points_against': points_against,
                    'goal_difference': goal_diff,
                    'position': h2h_position
                }
                print(f"{team_name}: {played} games, {points} pts, pos {h2h_position}")
        
        all_seasonal_data[season] = season_data
    
    return all_seasonal_data

def reconstruct_all_time_data(seasonal_data):
    """Reconstruct all-time data from seasonal records"""
    all_managers = {}
    
    # Collect all unique team names across seasons
    all_teams = set()
    for season_data in seasonal_data.values():
        all_teams.update(season_data.keys())
    
    print(f"\n=== FOUND TEAMS ACROSS ALL SEASONS ===")
    for team in sorted(all_teams):
        print(f"- {team}")
    
    # Reconstruct data for each team
    for team_name in all_teams:
        # Normalize team name
        normalized_name = normalize_team_name(team_name)
        
        if normalized_name not in all_managers:
            all_managers[normalized_name] = {
                'original_names': set(),
                'total_games': 0,
                'total_wins': 0,
                'total_draws': 0,
                'total_losses': 0,
                'total_points': 0,
                'total_points_for': 0,
                'total_points_against': 0,
                'total_goal_difference': 0,
                'seasons_played': 0,
                'season_positions': {},
                'season_records': {}
            }
        
        manager_data = all_managers[normalized_name]
        manager_data['original_names'].add(team_name)
        
        # Add seasonal data
        for season, season_teams in seasonal_data.items():
            if team_name in season_teams:
                team_season = season_teams[team_name]
                
                # Use best position if multiple teams map to same normalized name
                if season in manager_data['season_positions']:
                    if team_season['position'] and team_season['position'] < manager_data['season_positions'][season]:
                        manager_data['season_positions'][season] = team_season['position']
                else:
                    manager_data['season_positions'][season] = team_season['position']
                
                # Sum up statistics (or use best if multiple entries)
                if season not in manager_data['season_records']:
                    manager_data['season_records'][season] = team_season
                    manager_data['total_games'] += team_season['played']
                    manager_data['total_wins'] += team_season['won']
                    manager_data['total_draws'] += team_season['drawn']
                    manager_data['total_losses'] += team_season['lost']
                    manager_data['total_points'] += team_season['points']
                    manager_data['total_points_for'] += team_season['points_for']
                    manager_data['total_points_against'] += team_season['points_against']
                    manager_data['total_goal_difference'] += team_season['goal_difference']
    
    # Calculate derived statistics
    for normalized_name, data in all_managers.items():
        positions = [pos for pos in data['season_positions'].values() if pos is not None]
        data['seasons_played'] = len(positions)
        data['avg_points_per_game'] = data['total_points'] / data['total_games'] if data['total_games'] > 0 else 0
        data['avg_points_for'] = data['total_points_for'] / data['total_games'] if data['total_games'] > 0 else 0
        data['avg_points_against'] = data['total_points_against'] / data['total_games'] if data['total_games'] > 0 else 0
        data['average_position'] = sum(positions) / len(positions) if positions else None
        data['best_season_finish'] = min(positions) if positions else None
        data['worst_season_finish'] = max(positions) if positions else None
        data['championships'] = sum(1 for pos in positions if pos == 1)
        data['top_3_finishes'] = sum(1 for pos in positions if pos <= 3)
        data['current_season_position'] = data['season_positions'].get('2024/25', None)
    
    return all_managers

def normalize_team_name(name):
    """Normalize team names to their current standard"""
    name = name.strip()
    
    # CTU merging
    if name in ['Much Edu About Nothing', 'CTU']:
        return 'CTU'
    
    # FC Squirrel merging - any team with "Squirrel" becomes FC Squirrel
    if 'squirrel' in name.lower():
        return 'FC Squirrel'
    
    # Olympique Torch merging
    if 'torch' in name.lower() or 'olympic' in name.lower():
        return 'Olympique Torch'
    
    # Hodspurs merging
    if 'hodspurs' in name.lower():
        return 'Hodspurs'
    
    # Standard names
    known_teams = {
        'The Spice Boys': 'The Spice Boys',
        'Right Touch': 'Right Touch', 
        'Wizards of Woz': 'Wizards of Woz',
        'Venk': 'Venk',
        'Penandez': 'Penandez'
    }
    
    return known_teams.get(name, name)

def clear_and_insert_data(managers_data):
    """Clear existing data and insert reconstructed data"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing data
        cursor.execute("DELETE FROM eobdsl_season_history")
        cursor.execute("DELETE FROM eobdsl_managers")
        
        print(f"\n=== INSERTING RECONSTRUCTED DATA ===")
        
        for normalized_name, data in managers_data.items():
            # Skip "Average Team" as it's just a statistical summary
            if normalized_name == 'Average Team':
                continue
                
            print(f"\nInserting {normalized_name}:")
            print(f"  - Original names: {', '.join(data['original_names'])}")
            print(f"  - Total games: {data['total_games']}")
            print(f"  - Championships: {data['championships']}")
            print(f"  - Seasons: {data['season_positions']}")
            
            # Insert manager record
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
                normalized_name,
                data['seasons_played'],
                data['total_games'],
                data['total_wins'],
                data['total_draws'],
                data['total_losses'],
                data['total_points'],
                data['total_points_for'],
                data['total_points_against'],
                data['total_goal_difference'],
                data['avg_points_per_game'],
                data['avg_points_for'],
                data['avg_points_against'],
                data['current_season_position'],
                data['average_position'],
                data['best_season_finish'],
                data['worst_season_finish'],
                data['championships'],
                data['top_3_finishes']
            ))
            
            manager_id = cursor.fetchone()[0]
            
            # Insert season history
            for season, position in data['season_positions'].items():
                if position is not None:
                    cursor.execute("""
                        INSERT INTO eobdsl_season_history (manager_id, season, position)
                        VALUES (%s, %s, %s)
                    """, (manager_id, season, position))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("Data reconstruction completed successfully!")
        
    except Exception as e:
        logger.error(f"Error inserting reconstructed data: {e}")
        raise

def main():
    """Main function"""
    logger.info("Starting manager data reconstruction...")
    
    try:
        # Extract seasonal data
        seasonal_data = extract_seasonal_data()
        
        # Reconstruct all-time data
        managers_data = reconstruct_all_time_data(seasonal_data)
        
        # Insert into database
        clear_and_insert_data(managers_data)
        
        # Show final results
        print(f"\n=== RECONSTRUCTION COMPLETE ===")
        for name, data in managers_data.items():
            if name != 'Average Team':
                print(f"{name}: {data['total_games']} games, {data['championships']} titles, {data['seasons_played']} seasons")
        
    except Exception as e:
        logger.error(f"Manager data reconstruction failed: {e}")
        raise

if __name__ == "__main__":
    main()