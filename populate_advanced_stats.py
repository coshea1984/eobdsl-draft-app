#!/usr/bin/env python3
"""
Populate database with advanced stats from ranked_players.csv and fresh FPL data
"""

import pandas as pd
import json
import psycopg2
import os

def populate_database():
    """Update database with fresh data"""
    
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
    
    print("Updating player data with advanced stats...")
    
    updated_count = 0
    
    for player_data in fpl_data['elements']:
        player_name = f"{player_data['first_name']} {player_data['second_name']}"
        team_name = teams.get(player_data['team'], 'Unknown')
        position = positions.get(player_data['element_type'], 'Unknown')
        
        # Find matching advanced stats
        advanced_stats = ranked_df[ranked_df['name'] == player_name]
        
        # Get advanced stats if available
        xg = advanced_stats['xG'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['xG'].iloc[0]) else None
        xa = advanced_stats['xA'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['xA'].iloc[0]) else None
        npxg = advanced_stats['npxG'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['npxG'].iloc[0]) else None
        xg_chain = advanced_stats['xGChain'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['xGChain'].iloc[0]) else None
        market_val = advanced_stats['market_value'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['market_value'].iloc[0]) else None
        
        # Insert new player (EPL players were deleted above)
        cur.execute("""
            INSERT INTO player (
                name, position, team_name, league, fpl_price, total_points,
                goals_scored, assists, clean_sheets, minutes, form, selected_by_percent,
                yellow_cards, red_cards, bonus, starts, market_value,
                expected_goals, expected_assists, npxg, xg_chain, points_per_game
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """, (
            player_name, position, team_name, 'Premier League',
            player_data['now_cost'] / 10.0,  # Convert from FPL format
            player_data['total_points'],
            player_data['goals_scored'],
            player_data['assists'],
            player_data['clean_sheets'],
            player_data['minutes'],
            player_data['form'],
            player_data['selected_by_percent'],
            player_data['yellow_cards'],
            player_data['red_cards'],
            player_data['bonus'],
            player_data['starts'],
            market_val,
            xg, xa, npxg, xg_chain,
            player_data['points_per_game']
        ))
        
        updated_count += 1
    
    conn.commit()
    
    # Get stats
    cur.execute("SELECT COUNT(*) FROM player WHERE league = 'Premier League'")
    epl_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM player WHERE expected_goals IS NOT NULL")
    advanced_stats_count = cur.fetchone()[0]
    
    print(f"Updated {updated_count} players")
    print(f"EPL players in database: {epl_count}")
    print(f"Players with advanced stats: {advanced_stats_count}")
    
    # Show sample
    cur.execute("""
        SELECT name, expected_goals, expected_assists, market_value 
        FROM player 
        WHERE expected_goals IS NOT NULL 
        LIMIT 5
    """)
    
    print("\nSample players with advanced stats:")
    for row in cur.fetchall():
        name, xg, xa, market_val = row
        print(f"- {name}: xG={xg:.2f}, xA={xa:.2f}, Value=€{market_val}M")
    
    cur.close()
    conn.close()

if __name__ == "__main__":
    populate_database()