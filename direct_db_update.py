#!/usr/bin/env python3
"""
Direct database update with comprehensive player data
"""

import pandas as pd
import json
import psycopg2
import os

def update_database_direct():
    """Update database with comprehensive player data"""
    
    # Load data files
    with open('fpl_data.json', 'r') as f:
        fpl_data = json.load(f)
    
    ranked_df = pd.read_csv('ranked_players.csv')
    
    # Get database connection
    database_url = os.environ.get('DATABASE_URL')
    conn = psycopg2.connect(database_url)
    cur = conn.cursor()
    
    # Team mapping
    teams = {team['id']: team['name'] for team in fpl_data['teams']}
    positions = {1: 'GK', 2: 'DEF', 3: 'MID', 4: 'FWD'}
    
    print("Clearing existing EPL players...")
    cur.execute("DELETE FROM player WHERE league = 'Premier League'")
    
    print("Inserting fresh player data with advanced stats...")
    
    inserted_count = 0
    
    for player_data in fpl_data['elements']:
        try:
            player_name = f"{player_data['first_name']} {player_data['second_name']}"
            team_name = teams.get(player_data['team'], 'Unknown')
            position = positions.get(player_data['element_type'], 'Unknown')
            
            # Find matching advanced stats
            advanced_stats = ranked_df[ranked_df['name'] == player_name]
            
            # Get advanced stats safely
            xg = float(advanced_stats['xG'].iloc[0]) if not advanced_stats.empty and pd.notna(advanced_stats['xG'].iloc[0]) else None
            xa = float(advanced_stats['xA'].iloc[0]) if not advanced_stats.empty and pd.notna(advanced_stats['xA'].iloc[0]) else None
            npxg_val = float(advanced_stats['npxG'].iloc[0]) if not advanced_stats.empty and pd.notna(advanced_stats['npxG'].iloc[0]) else None
            xg_chain_val = float(advanced_stats['xGChain'].iloc[0]) if not advanced_stats.empty and pd.notna(advanced_stats['xGChain'].iloc[0]) else None
            
            # Market value - handle string values
            market_val = None
            if not advanced_stats.empty and 'market_value' in advanced_stats.columns:
                mv = advanced_stats['market_value'].iloc[0]
                if pd.notna(mv) and str(mv) != 'Not disclosed':
                    try:
                        market_val = float(mv)
                    except:
                        market_val = None
            
            # Insert player with all data
            cur.execute("""
                INSERT INTO player (
                    name, position, team_name, league, fpl_price, total_points,
                    goals_scored, assists, clean_sheets, minutes, form, selected_by_percent,
                    yellow_cards, red_cards, bonus, starts, market_value,
                    expected_goals, expected_assists, npxg, xg_chain, points_per_game,
                    injury_status, season
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
            """, (
                player_name, position, team_name, 'Premier League',
                float(player_data['now_cost']) / 10.0,  # Convert from FPL format
                int(player_data['total_points']),
                int(player_data['goals_scored']),
                int(player_data['assists']),
                int(player_data['clean_sheets']),
                int(player_data['minutes']),
                float(player_data['form']) if player_data['form'] else 0.0,
                float(player_data['selected_by_percent']) if player_data['selected_by_percent'] else 0.0,
                int(player_data['yellow_cards']),
                int(player_data['red_cards']),
                int(player_data['bonus']),
                int(player_data['starts']),
                market_val,
                xg, xa, npxg_val, xg_chain_val,
                float(player_data['points_per_game']) if player_data['points_per_game'] else 0.0,
                'Available',
                '2024-25'
            ))
            
            inserted_count += 1
            
        except Exception as e:
            print(f"Error inserting {player_name}: {e}")
            continue
    
    conn.commit()
    
    # Get final stats
    cur.execute("SELECT COUNT(*) FROM player WHERE league = 'Premier League'")
    epl_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM player WHERE expected_goals IS NOT NULL")
    advanced_stats_count = cur.fetchone()[0]
    
    print(f"Successfully inserted {inserted_count} EPL players")
    print(f"Players with advanced stats: {advanced_stats_count}")
    
    # Show sample players with rich data
    cur.execute("""
        SELECT name, expected_goals, expected_assists, market_value, total_points
        FROM player 
        WHERE expected_goals IS NOT NULL 
        ORDER BY total_points DESC
        LIMIT 10
    """)
    
    print("\nTop players with advanced stats:")
    for row in cur.fetchall():
        name, xg, xa, market_val, points = row
        market_str = f"€{market_val}M" if market_val else "N/A"
        print(f"- {name}: {points} pts, xG={xg:.2f}, xA={xa:.2f}, Value={market_str}")
    
    cur.close()
    conn.close()
    
    print("\nDatabase update complete!")

if __name__ == "__main__":
    update_database_direct()