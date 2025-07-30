#!/usr/bin/env python3
"""
Fix team name inconsistencies by merging data from name variations
"""

import psycopg2
import os
import logging
from collections import defaultdict

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_all_managers():
    """Get all managers from database with their data"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, manager_name, seasons_played, total_games, total_wins, total_draws,
                   total_losses, total_points, total_points_for, total_points_against,
                   goal_difference, avg_points_per_game, avg_points_for, avg_points_against,
                   current_season_position, average_position, best_season_finish,
                   worst_season_finish, championships, top_3_finishes
            FROM eobdsl_managers
            ORDER BY manager_name
        """)
        
        managers = cursor.fetchall()
        
        # Also get season history for each manager
        manager_seasons = {}
        for manager in managers:
            manager_id = manager[0]
            cursor.execute("""
                SELECT season, position FROM eobdsl_season_history 
                WHERE manager_id = %s ORDER BY season
            """, (manager_id,))
            manager_seasons[manager_id] = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return managers, manager_seasons
        
    except Exception as e:
        logger.error(f"Error getting managers: {e}")
        raise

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
    
    # Hodspurs merging - any team with "Hodspurs" becomes Hodspurs
    if 'hodspurs' in name.lower() or name.lower() == 'fc hodspurs':
        return 'Hodspurs'
    
    # Other standard names
    if name == 'The Spice Boys':
        return 'The Spice Boys'
    if name == 'Right Touch':
        return 'Right Touch'
    if name == 'Wizards of Woz':
        return 'Wizards of Woz'
    if name == 'Venk':
        return 'Venk'
    if name == 'Penandez':
        return 'Penandez'
    
    # Return as-is if no match
    return name

def merge_managers():
    """Merge managers with same normalized names"""
    try:
        managers, manager_seasons = get_all_managers()
        
        # Group managers by normalized name
        normalized_groups = defaultdict(list)
        for manager in managers:
            normalized_name = normalize_team_name(manager[1])  # manager_name is at index 1
            normalized_groups[normalized_name].append(manager)
        
        # Show what will be merged
        print("\n=== TEAM NAME MERGING PLAN ===")
        for normalized_name, group in normalized_groups.items():
            if len(group) > 1:
                original_names = [m[1] for m in group]
                print(f"{normalized_name}: Merging {original_names}")
            else:
                print(f"{normalized_name}: No changes needed")
        
        # Clear existing data
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM eobdsl_season_history")
        cursor.execute("DELETE FROM eobdsl_managers")
        
        # Merge and insert new data
        for normalized_name, group in normalized_groups.items():
            # Merge all data for this normalized name
            merged_data = merge_manager_data(group, manager_seasons)
            
            # Insert merged manager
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
                merged_data['seasons_played'],
                merged_data['total_games'],
                merged_data['total_wins'],
                merged_data['total_draws'],
                merged_data['total_losses'],
                merged_data['total_points'],
                merged_data['total_points_for'],
                merged_data['total_points_against'],
                merged_data['goal_difference'],
                merged_data['avg_points_per_game'],
                merged_data['avg_points_for'],
                merged_data['avg_points_against'],
                merged_data['current_season_position'],
                merged_data['average_position'],
                merged_data['best_season_finish'],
                merged_data['worst_season_finish'],
                merged_data['championships'],
                merged_data['top_3_finishes']
            ))
            
            new_manager_id = cursor.fetchone()[0]
            
            # Insert season history
            for season, position in merged_data['season_positions'].items():
                if position is not None:
                    cursor.execute("""
                        INSERT INTO eobdsl_season_history (manager_id, season, position)
                        VALUES (%s, %s, %s)
                    """, (new_manager_id, season, position))
            
            logger.info(f"Merged and inserted {normalized_name}: {merged_data['total_games']} games, {merged_data['championships']} titles")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("Team name merging completed successfully!")
        
    except Exception as e:
        logger.error(f"Error merging managers: {e}")
        raise

def merge_manager_data(group, manager_seasons):
    """Merge data from multiple manager records"""
    # Sum up totals
    total_games = sum(m[3] for m in group)  # total_games at index 3
    total_wins = sum(m[4] for m in group)
    total_draws = sum(m[5] for m in group)
    total_losses = sum(m[6] for m in group)
    total_points = sum(m[7] for m in group)
    total_points_for = sum(m[8] for m in group)
    total_points_against = sum(m[9] for m in group)
    goal_difference = sum(m[10] for m in group)
    
    # Calculate averages
    avg_points_per_game = total_points / total_games if total_games > 0 else 0
    avg_points_for = total_points_for / total_games if total_games > 0 else 0
    avg_points_against = total_points_against / total_games if total_games > 0 else 0
    
    # Merge season positions - combine all season data
    all_season_positions = {}
    
    for manager in group:
        manager_id = manager[0]
        if manager_id in manager_seasons:
            for season, position in manager_seasons[manager_id]:
                # If we already have a position for this season, keep the better one (lower number)
                if season in all_season_positions:
                    if position < all_season_positions[season]:
                        all_season_positions[season] = position
                else:
                    all_season_positions[season] = position
    
    # Calculate stats from merged season positions
    positions = [pos for pos in all_season_positions.values() if pos is not None]
    seasons_played = len(positions)
    average_position = sum(positions) / len(positions) if positions else None
    best_season_finish = min(positions) if positions else None
    worst_season_finish = max(positions) if positions else None
    championships = sum(1 for pos in positions if pos == 1)
    top_3_finishes = sum(1 for pos in positions if pos <= 3)
    
    # Current season position (2024/25)
    current_season_position = all_season_positions.get('2024/25', None)
    
    return {
        'seasons_played': seasons_played,
        'total_games': total_games,
        'total_wins': total_wins,
        'total_draws': total_draws,
        'total_losses': total_losses,
        'total_points': total_points,
        'total_points_for': total_points_for,
        'total_points_against': total_points_against,
        'goal_difference': goal_difference,
        'avg_points_per_game': avg_points_per_game,
        'avg_points_for': avg_points_for,
        'avg_points_against': avg_points_against,
        'current_season_position': current_season_position,
        'average_position': average_position,
        'best_season_finish': best_season_finish,
        'worst_season_finish': worst_season_finish,
        'championships': championships,
        'top_3_finishes': top_3_finishes,
        'season_positions': all_season_positions
    }

def main():
    """Main function"""
    logger.info("Starting team name merging process...")
    
    try:
        # Show current data
        managers, _ = get_all_managers()
        print(f"\nCurrent managers in database: {len(managers)}")
        for manager in managers:
            print(f"- {manager[1]} ({manager[3]} games, {manager[18]} titles)")
        
        # Perform merging
        merge_managers()
        
        # Show final data
        managers, _ = get_all_managers()
        print(f"\n=== FINAL MERGED RESULTS ===")
        print(f"Total managers after merging: {len(managers)}")
        for manager in managers:
            print(f"- {manager[1]} ({manager[3]} games, {manager[18]} titles)")
        
    except Exception as e:
        logger.error(f"Team name merging failed: {e}")
        raise

if __name__ == "__main__":
    main()