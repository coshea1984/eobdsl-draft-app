#!/usr/bin/env python3
"""
Import comprehensive EOBDSL history data into the database
"""

import os
import pandas as pd
import psycopg2
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_db_connection():
    return psycopg2.connect(os.environ.get('DATABASE_URL'))

def parse_hall_of_fame_data():
    """Parse the Hall of Fame sheet for manager statistics"""
    file_path = 'attached_assets/EOBDSL History_1753899873889.xlsx'
    df = pd.read_excel(file_path, sheet_name='Hall of Fame', header=None)
    
    # Find the actual data rows - skip headers and empty rows
    managers_data = []
    data_started = False
    
    for idx, row in df.iterrows():
        if pd.isna(row.iloc[0]):
            continue
            
        manager_name = str(row.iloc[0]).strip()
        
        # Skip header rows and special entries
        if manager_name in ['Hall of Fame', '2020/21', 'Average Team', '', 'NaN'] or 'Time' in manager_name:
            continue
            
        # Skip if the name looks like a header or contains invalid data
        if manager_name in ['CTU', 'Penandez'] and 'Year' in str(row.iloc[12]):
            continue
            
        # Define helper functions first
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
        
        # Check if this is actual manager data (has numeric data in key columns)
        try:
            played = row.iloc[1]
            if pd.isna(played) or not str(played).replace('.', '').isdigit():
                continue
        except:
            continue
            
        # Extract basic season stats (2020/21) with safe conversion
        played = safe_int(row.iloc[1])
        won = safe_int(row.iloc[2])
        drawn = safe_int(row.iloc[3])
        lost = safe_int(row.iloc[4])
        points = safe_int(row.iloc[5])
        points_for = safe_int(row.iloc[6])
        points_against = safe_int(row.iloc[7])
        goal_diff = safe_int(row.iloc[8])
        
        all_time_played = safe_int(row.iloc[12] if len(row) > 12 else 0)
        all_time_won = safe_int(row.iloc[13] if len(row) > 13 else 0)
        all_time_drawn = safe_int(row.iloc[14] if len(row) > 14 else 0)
        all_time_lost = safe_int(row.iloc[15] if len(row) > 15 else 0)
        all_time_points = safe_int(row.iloc[16] if len(row) > 16 else 0)
        all_time_pf = safe_int(row.iloc[17] if len(row) > 17 else 0)
        all_time_pa = safe_int(row.iloc[18] if len(row) > 18 else 0)
        all_time_gd = safe_int(row.iloc[19] if len(row) > 19 else 0)
        
        # Extract averages (columns 21-24)
        avg_pf = safe_float(row.iloc[21] if len(row) > 21 else 0)
        avg_pa = safe_float(row.iloc[22] if len(row) > 22 else 0)
        avg_diff = safe_float(row.iloc[23] if len(row) > 23 else 0)
        ppg = safe_float(row.iloc[24] if len(row) > 24 else 0)
        
        # Extract season positions (columns 26-30)
        pos_20_21 = safe_int(row.iloc[26] if len(row) > 26 else None, None)
        pos_21_22 = safe_int(row.iloc[27] if len(row) > 27 else None, None)
        pos_22_23 = safe_int(row.iloc[28] if len(row) > 28 else None, None)
        pos_23_24 = safe_int(row.iloc[29] if len(row) > 29 else None, None)
        pos_24_25 = safe_int(row.iloc[30] if len(row) > 30 else None, None)
        avg_position = safe_float(row.iloc[31] if len(row) > 31 else None, None)
        
        # Extract total points positions (columns 34-38)
        tp_pos_20_21 = safe_int(row.iloc[34] if len(row) > 34 else None, None)
        tp_pos_21_22 = safe_int(row.iloc[35] if len(row) > 35 else None, None)
        tp_pos_22_23 = safe_int(row.iloc[36] if len(row) > 36 else None, None)
        tp_pos_23_24 = safe_int(row.iloc[37] if len(row) > 37 else None, None)
        tp_pos_24_25 = safe_int(row.iloc[38] if len(row) > 38 else None, None)
        tp_avg_position = safe_float(row.iloc[39] if len(row) > 39 else None, None)
        
        # Calculate stats based on available positions
        valid_positions = [p for p in [pos_20_21, pos_21_22, pos_22_23, pos_23_24, pos_24_25] 
                          if p is not None and p > 0]
        
        managers_data.append({
            'manager_name': manager_name,
            'seasons_played': len(valid_positions),
            'total_games': all_time_played,
            'total_wins': all_time_won,
            'total_draws': all_time_drawn,
            'total_losses': all_time_lost,
            'total_points': all_time_points,
            'total_points_for': all_time_pf,
            'total_points_against': all_time_pa,
            'goal_difference': all_time_gd,
            'avg_points_per_game': ppg,
            'avg_points_for': avg_pf,
            'avg_points_against': avg_pa,
            'current_season_position': pos_24_25,
            'average_position': avg_position,
            'best_season_finish': min(valid_positions) if valid_positions else None,
            'worst_season_finish': max(valid_positions) if valid_positions else None,
            'championships': sum([1 for p in valid_positions if p == 1]),
            'top_3_finishes': sum([1 for p in valid_positions if p <= 3]),
            'season_positions': {
                '2020/21': pos_20_21,
                '2021/22': pos_21_22,
                '2022/23': pos_22_23,
                '2023/24': pos_23_24,
                '2024/25': pos_24_25,
            }
        })
    
    return managers_data

def create_manager_tables():
    """Create tables for EOBDSL manager data"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Create EOBDSL managers table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS eobdsl_managers (
                id SERIAL PRIMARY KEY,
                manager_name VARCHAR(100) UNIQUE NOT NULL,
                seasons_played INTEGER DEFAULT 0,
                total_games INTEGER DEFAULT 0,
                total_wins INTEGER DEFAULT 0,
                total_draws INTEGER DEFAULT 0,
                total_losses INTEGER DEFAULT 0,
                total_points INTEGER DEFAULT 0,
                total_points_for INTEGER DEFAULT 0,
                total_points_against INTEGER DEFAULT 0,
                goal_difference INTEGER DEFAULT 0,
                avg_points_per_game DECIMAL(5,2) DEFAULT 0.00,
                avg_points_for DECIMAL(6,2) DEFAULT 0.00,
                avg_points_against DECIMAL(6,2) DEFAULT 0.00,
                current_season_position INTEGER,
                average_position DECIMAL(3,1),
                best_season_finish INTEGER,
                worst_season_finish INTEGER,
                championships INTEGER DEFAULT 0,
                top_3_finishes INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create season history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS eobdsl_season_history (
                id SERIAL PRIMARY KEY,
                manager_id INTEGER REFERENCES eobdsl_managers(id),
                season VARCHAR(20) NOT NULL,
                position INTEGER,
                games_played INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                draws INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                points INTEGER DEFAULT 0,
                points_for INTEGER DEFAULT 0,
                points_against INTEGER DEFAULT 0,
                goal_difference INTEGER DEFAULT 0,
                UNIQUE(manager_id, season)
            )
        """)
        
        conn.commit()
        logger.info("Manager tables created successfully")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error creating tables: {e}")
    finally:
        cursor.close()
        conn.close()

def import_manager_data():
    """Import all manager data from Excel file"""
    managers_data = parse_hall_of_fame_data()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        for manager in managers_data:
            # Insert or update manager record
            cursor.execute("""
                INSERT INTO eobdsl_managers (
                    manager_name, seasons_played, total_games, total_wins, total_draws,
                    total_losses, total_points, total_points_for, total_points_against,
                    goal_difference, avg_points_per_game, avg_points_for, avg_points_against,
                    current_season_position, average_position, best_season_finish,
                    worst_season_finish, championships, top_3_finishes
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) ON CONFLICT (manager_name) DO UPDATE SET
                    seasons_played = EXCLUDED.seasons_played,
                    total_games = EXCLUDED.total_games,
                    total_wins = EXCLUDED.total_wins,
                    total_draws = EXCLUDED.total_draws,
                    total_losses = EXCLUDED.total_losses,
                    total_points = EXCLUDED.total_points,
                    total_points_for = EXCLUDED.total_points_for,
                    total_points_against = EXCLUDED.total_points_against,
                    goal_difference = EXCLUDED.goal_difference,
                    avg_points_per_game = EXCLUDED.avg_points_per_game,
                    avg_points_for = EXCLUDED.avg_points_for,
                    avg_points_against = EXCLUDED.avg_points_against,
                    current_season_position = EXCLUDED.current_season_position,
                    average_position = EXCLUDED.average_position,
                    best_season_finish = EXCLUDED.best_season_finish,
                    worst_season_finish = EXCLUDED.worst_season_finish,
                    championships = EXCLUDED.championships,
                    top_3_finishes = EXCLUDED.top_3_finishes,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
            """, (
                manager['manager_name'], manager['seasons_played'], manager['total_games'],
                manager['total_wins'], manager['total_draws'], manager['total_losses'],
                manager['total_points'], manager['total_points_for'], manager['total_points_against'],
                manager['goal_difference'], manager['avg_points_per_game'], manager['avg_points_for'],
                manager['avg_points_against'], manager['current_season_position'], manager['average_position'],
                manager['best_season_finish'], manager['worst_season_finish'], manager['championships'],
                manager['top_3_finishes']
            ))
            
            manager_id_result = cursor.fetchone()
            if manager_id_result:
                manager_id = manager_id_result[0]
                
                # Insert season history
                for season, position in manager['season_positions'].items():
                    if position:
                        cursor.execute("""
                            INSERT INTO eobdsl_season_history (manager_id, season, position)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (manager_id, season) DO UPDATE SET
                                position = EXCLUDED.position
                        """, (manager_id, season, position))
                
                logger.info(f"Imported {manager['manager_name']}: {manager['total_games']} games, {manager['championships']} titles")
        
        conn.commit()
        logger.info(f"Successfully imported {len(managers_data)} EOBDSL managers")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error importing managers: {e}")
    finally:
        cursor.close()
        conn.close()

def main():
    """Main function to import all EOBDSL history"""
    logger.info("Starting EOBDSL history import...")
    create_manager_tables()
    import_manager_data()
    logger.info("EOBDSL history import completed!")

if __name__ == '__main__':
    main()