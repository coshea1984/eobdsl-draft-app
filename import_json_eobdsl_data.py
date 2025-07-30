#!/usr/bin/env python3
"""
Import EOBDSL data from accurate JSON file
"""

import json
import psycopg2
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def import_json_data():
    """Import EOBDSL data from JSON file"""
    
    # Load JSON data
    with open('attached_assets/hall_of_fame_history_1753903312218.json', 'r') as f:
        data = json.load(f)
    
    # Extract valid team records (ignore empty season_stats and NaN entries)
    valid_teams = {}
    
    for record in data:
        team_name = record['team']
        season_stats = record.get('season_stats', {})
        
        # Skip records with no season data or invalid team names
        if (not season_stats or 
            team_name.startswith('20') or  # Skip year headers like "2021/22"
            'NaN' in str(record.get('avg_position', '')) or
            team_name in ['Average Team']):  # Skip statistical averages
            continue
        
        # Normalize team names
        normalized_name = normalize_team_name(team_name)
        if not normalized_name:
            continue
        
        # If we already have this team, merge the data (take the one with more seasons)
        if normalized_name in valid_teams:
            if len(season_stats) > len(valid_teams[normalized_name]['season_stats']):
                valid_teams[normalized_name] = record
        else:
            valid_teams[normalized_name] = record
    
    # Calculate championships based on position 1 finishes
    championships = {}
    season_winners = {}
    
    for team_name, record in valid_teams.items():
        championships[team_name] = 0
        for season, stats in record['season_stats'].items():
            position = stats.get('position')
            if position == 1:
                championships[team_name] += 1
                season_winners[season] = team_name
    
    print("=== JSON DATA IMPORT ===")
    print(f"Found {len(valid_teams)} valid teams")
    
    print(f"\n=== SEASON WINNERS ===")
    for season in sorted(season_winners.keys()):
        winner = season_winners[season]
        print(f"{season}: {winner}")
    
    print(f"\n=== CHAMPIONSHIP TOTALS ===")
    sorted_champs = sorted(championships.items(), key=lambda x: x[1], reverse=True)
    for team, titles in sorted_champs:
        if titles > 0:
            print(f"🏆 {team}: {titles} championship{'s' if titles != 1 else ''}")
    
    # Import to database
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing data
        cursor.execute("DELETE FROM eobdsl_season_history")
        cursor.execute("DELETE FROM eobdsl_managers")
        
        # Insert each team
        for normalized_name, record in valid_teams.items():
            season_stats = record['season_stats']
            
            # Calculate statistics
            positions = [stats['position'] for stats in season_stats.values() if 'position' in stats]
            seasons_played = len(positions)
            total_games = seasons_played * 38  # Standard season length
            
            if positions:
                average_position = sum(positions) / len(positions)
                best_finish = min(positions)
                worst_finish = max(positions)
                top_3_finishes = sum(1 for pos in positions if pos <= 3)
            else:
                average_position = None
                best_finish = None
                worst_finish = None
                top_3_finishes = 0
            
            # Get current season position (2024/2025)
            current_position = None
            for season, stats in season_stats.items():
                if '2024' in season or '2025' in season:
                    current_position = stats.get('position')
                    break
            
            team_championships = championships.get(normalized_name, 0)
            
            print(f"\nInserting {normalized_name}:")
            print(f"  Seasons: {seasons_played}, Championships: {team_championships}")
            print(f"  Season data: {season_stats}")
            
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
                normalized_name, seasons_played, total_games, 0, 0, 0, 0, 0, 0, 0,
                0.0, 0.0, 0.0, current_position, average_position, best_finish,
                worst_finish, team_championships, top_3_finishes
            ))
            
            manager_id = cursor.fetchone()[0]
            
            # Insert season history
            for season, stats in season_stats.items():
                position = stats.get('position')
                if position is not None:
                    # Convert season format from "2021/2022" to "2021/22"
                    season_short = convert_season_format(season)
                    cursor.execute("""
                        INSERT INTO eobdsl_season_history (manager_id, season, position)
                        VALUES (%s, %s, %s)
                    """, (manager_id, season_short, position))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("JSON data import completed successfully!")
        
    except Exception as e:
        logger.error(f"Error importing JSON data: {e}")
        raise

def normalize_team_name(name):
    """Normalize team names to current standards"""
    name = name.strip()
    
    # Team name mappings
    if name in ['Much Edu About Nothing', 'CTU']:
        return 'CTU'
    elif 'squirrel' in name.lower() or name == 'Team Squirrel' or name == 'LA Squirrels':
        return 'FC Squirrel'
    elif 'torch' in name.lower() or 'Olympic' in name:
        return 'Olympique Torch'
    elif 'hodspurs' in name.lower() or name == 'FC Hodspurs':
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
    
    return None  # Skip unknown teams

def convert_season_format(season):
    """Convert season format from 2021/2022 to 2021/22"""
    if '/' in season:
        parts = season.split('/')
        if len(parts) == 2:
            return f"{parts[0]}/{parts[1][-2:]}"
    return season

def main():
    """Main function"""
    logger.info("Starting JSON data import...")
    import_json_data()

if __name__ == "__main__":
    main()