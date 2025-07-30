#!/usr/bin/env python3
"""
Import updated EOBDSL historical data from CSV files
This script processes the comprehensive CSV data exported from Numbers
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

def clear_existing_data():
    """Clear existing EOBDSL data before importing fresh data"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing data
        cursor.execute("DELETE FROM eobdsl_season_history")
        cursor.execute("DELETE FROM eobdsl_managers")
        
        conn.commit()
        cursor.close()
        conn.close()
        logger.info("Cleared existing EOBDSL data")
        
    except Exception as e:
        logger.error(f"Error clearing existing data: {e}")
        raise

def parse_hall_of_fame_data():
    """Parse the Hall of Fame summary data"""
    try:
        # Read the Hall of Fame CSV file
        df = pd.read_csv('attached_assets/Hall of Fame-Table 1_1753900969716.csv')
        
        managers_data = []
        
        # Data processing - manager information is in column 11 (All Time section)
        
        # Process each row starting from the data section
        for idx, row in df.iterrows():
            if idx <= 1:  # Skip first 2 header rows only
                continue
                
            manager_name = str(row.iloc[11]).strip()  # All Time manager name column (12th column)
            
            # Stop processing when we hit empty rows, summary data, or separators
            if (pd.isna(manager_name) or 
                manager_name in ['', 'nan', 'Hall of Fame', 'All Time'] or 
                'League Winners' in manager_name or
                'H2H League' in manager_name or
                'Highest Points' in manager_name or
                'Lowest Points' in manager_name or
                manager_name.startswith('2021/22') or
                manager_name.startswith('2022/23') or
                manager_name.startswith('2023/24') or
                manager_name.startswith('2024/25')):
                continue
            
            # Handle name mappings for consistency
            if manager_name == 'CTU':
                manager_name = 'Much Edu About Nothing'
            elif manager_name == 'FC Squirrels':
                manager_name = 'FC Squirrel'
            elif manager_name == 'Team Squirrel':
                manager_name = 'FC Squirrel'
            elif manager_name == 'LA Squirrels':
                manager_name = 'FC Squirrel'
            
            # Extract all-time statistics (All Time section columns)
            total_games = safe_int(row.iloc[12])  # Played
            total_wins = safe_int(row.iloc[13])   # Won
            total_draws = safe_int(row.iloc[14])  # Drawn
            total_losses = safe_int(row.iloc[15]) # Lost
            total_points = safe_int(row.iloc[16]) # Pts
            
            # Clean up points for/against (remove commas)
            pf_str = str(row.iloc[17]).replace(',', '').replace('"', '').strip()
            pa_str = str(row.iloc[18]).replace(',', '').replace('"', '').strip()
            total_points_for = safe_int(pf_str)
            total_points_against = safe_int(pa_str)
            goal_difference = safe_int(row.iloc[19])
            
            avg_points_for = safe_float(row.iloc[21])
            avg_points_against = safe_float(row.iloc[22])
            avg_diff = safe_float(row.iloc[23])
            avg_points_per_game = safe_float(row.iloc[24])
            
            # Extract season positions from H2H Position columns (26-30)
            season_2020_21 = safe_int(row.iloc[26]) if not pd.isna(row.iloc[26]) and str(row.iloc[26]).strip() not in ['N/A', ''] else None
            season_2021_22 = safe_int(row.iloc[27]) if not pd.isna(row.iloc[27]) and str(row.iloc[27]).strip() not in ['N/A', ''] else None
            season_2022_23 = safe_int(row.iloc[28]) if not pd.isna(row.iloc[28]) and str(row.iloc[28]).strip() not in ['N/A', ''] else None
            season_2023_24 = safe_int(row.iloc[29]) if not pd.isna(row.iloc[29]) and str(row.iloc[29]).strip() not in ['N/A', ''] else None
            season_2024_25 = safe_int(row.iloc[30]) if not pd.isna(row.iloc[30]) and str(row.iloc[30]).strip() not in ['N/A', ''] else None
            
            # Calculate average position
            positions = [pos for pos in [season_2020_21, season_2021_22, season_2022_23, season_2023_24, season_2024_25] if pos is not None]
            average_position = sum(positions) / len(positions) if positions else None
            
            # Count championships (1st place finishes)
            championships = sum(1 for pos in positions if pos == 1)
            
            # Count top 3 finishes
            top_3_finishes = sum(1 for pos in positions if pos <= 3)
            
            # Find best and worst season finishes
            best_season_finish = min(positions) if positions else None
            worst_season_finish = max(positions) if positions else None
            
            # Current season position (2024/25)
            current_season_position = season_2024_25
            
            # Calculate seasons played
            seasons_played = len(positions)
            
            if total_games > 0:  # Only include managers with actual game data
                manager_data = {
                    'manager_name': manager_name,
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
                    'season_positions': {
                        '2020/21': season_2020_21,
                        '2021/22': season_2021_22,
                        '2022/23': season_2022_23,
                        '2023/24': season_2023_24,
                        '2024/25': season_2024_25
                    }
                }
                managers_data.append(manager_data)
                logger.info(f"Parsed {manager_name}: {total_games} games, {championships} titles")
        
        return managers_data
        
    except Exception as e:
        logger.error(f"Error parsing Hall of Fame data: {e}")
        raise

def insert_manager_data(managers_data):
    """Insert manager data into database"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        for manager in managers_data:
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
                manager['manager_name'],
                manager['seasons_played'],
                manager['total_games'],
                manager['total_wins'],
                manager['total_draws'],
                manager['total_losses'],
                manager['total_points'],
                manager['total_points_for'],
                manager['total_points_against'],
                manager['goal_difference'],
                manager['avg_points_per_game'],
                manager['avg_points_for'],
                manager['avg_points_against'],
                manager['current_season_position'],
                manager['average_position'],
                manager['best_season_finish'],
                manager['worst_season_finish'],
                manager['championships'],
                manager['top_3_finishes']
            ))
            
            manager_id = cursor.fetchone()[0]
            
            # Insert season history records
            for season, position in manager['season_positions'].items():
                if position is not None:
                    cursor.execute("""
                        INSERT INTO eobdsl_season_history (manager_id, season, position)
                        VALUES (%s, %s, %s)
                    """, (manager_id, season, position))
        
        conn.commit()
        cursor.close()
        conn.close()
        logger.info(f"Successfully inserted {len(managers_data)} managers into database")
        
    except Exception as e:
        logger.error(f"Error inserting manager data: {e}")
        raise

def main():
    """Main import function"""
    logger.info("Starting updated EOBDSL history import...")
    
    try:
        # Clear existing data
        clear_existing_data()
        
        # Parse Hall of Fame data
        managers_data = parse_hall_of_fame_data()
        
        if not managers_data:
            logger.error("No manager data found to import")
            return
        
        # Insert into database
        insert_manager_data(managers_data)
        
        logger.info("Updated EOBDSL history import completed successfully!")
        
        # Print summary
        total_managers = len(managers_data)
        total_games = sum(m['total_games'] for m in managers_data)
        champions = [m for m in managers_data if m['championships'] > 0]
        
        print(f"\n=== IMPORT SUMMARY ===")
        print(f"Total Managers: {total_managers}")
        print(f"Total Games: {total_games}")
        print(f"Managers with Championships: {len(champions)}")
        
        if champions:
            print(f"\n=== CHAMPIONS ===")
            for champ in sorted(champions, key=lambda x: x['championships'], reverse=True):
                print(f"{champ['manager_name']}: {champ['championships']} titles")
        
    except Exception as e:
        logger.error(f"Import failed: {e}")
        raise

if __name__ == "__main__":
    main()