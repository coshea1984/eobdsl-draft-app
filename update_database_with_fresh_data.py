#!/usr/bin/env python3
"""
Update the database with fresh FPL data and advanced statistics
"""

import pandas as pd
import json
from sqlalchemy import create_engine, text
import os
from models import Player, db
from app import app

def update_player_database():
    """Update database with fresh FPL data and advanced stats"""
    
    print("Loading fresh FPL data...")
    
    # Load the FPL data
    with open('fpl_data.json', 'r') as f:
        fpl_data = json.load(f)
    
    # Load the ranked players CSV with advanced stats
    ranked_df = pd.read_csv('ranked_players.csv')
    
    # Load team mapping from FPL data
    teams = {team['id']: team['name'] for team in fpl_data['teams']}
    positions = {1: 'GK', 2: 'DEF', 3: 'MID', 4: 'FWD'}
    
    with app.app_context():
        print("Clearing existing EPL players...")
        # Remove existing EPL players to avoid duplicates
        Player.query.filter_by(league='Premier League').delete()
        
        print("Processing FPL players...")
        
        for player_data in fpl_data['elements']:
            # Get basic FPL data
            player_name = f"{player_data['first_name']} {player_data['second_name']}"
            team_name = teams.get(player_data['team'], 'Unknown')
            position = positions.get(player_data['element_type'], 'Unknown')
            
            # Find matching advanced stats from ranked_players.csv
            advanced_stats = ranked_df[ranked_df['name'] == player_name]
            
            # Create new player with comprehensive data
            player = Player(
                # Basic Info
                name=player_name,
                position=position,
                team_name=team_name,
                league='Premier League',
                
                # FPL Pricing & Points
                fpl_price=player_data['now_cost'] / 10.0,  # Convert from FPL format
                total_points=player_data['total_points'],
                
                # Performance Stats
                goals_scored=player_data['goals_scored'],
                assists=player_data['assists'],
                minutes=player_data['minutes'],
                starts=player_data['starts'],
                clean_sheets=player_data['clean_sheets'],
                yellow_cards=player_data['yellow_cards'],
                red_cards=player_data['red_cards'],
                bonus=player_data['bonus'],
                
                # FPL Specific
                form=player_data['form'],
                selected_by_percent=player_data['selected_by_percent'],
                transfers_in_event=player_data['transfers_in_event'],
                transfers_out_event=player_data['transfers_out_event'],
                
                # ICT Stats
                influence=player_data.get('influence'),
                creativity=player_data.get('creativity'),
                threat=player_data.get('threat'),
                ict_index=player_data.get('ict_index'),
                
                # Advanced Stats from ranked_players.csv
                expected_goals=advanced_stats['xG'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['xG'].iloc[0]) else None,
                expected_assists=advanced_stats['xA'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['xA'].iloc[0]) else None,
                
                # Market Value from Transfermarkt
                market_value=advanced_stats['market_value'].iloc[0] if not advanced_stats.empty and pd.notna(advanced_stats['market_value'].iloc[0]) else None,
                
                # Status
                status='Available'
            )
            
            db.session.add(player)
        
        print("Committing changes to database...")
        db.session.commit()
        
        # Get final count
        total_players = Player.query.count()
        epl_players = Player.query.filter_by(league='Premier League').count()
        
        print(f"Database updated successfully!")
        print(f"Total players in database: {total_players}")
        print(f"EPL players: {epl_players}")
        
        # Show sample of updated players with advanced stats
        sample_players = Player.query.filter(
            Player.expected_goals.isnot(None)
        ).limit(5).all()
        
        print("\nSample players with advanced stats:")
        for player in sample_players:
            print(f"- {player.name}: xG={player.expected_goals}, xA={player.expected_assists}, Value=€{player.market_value}M")

if __name__ == "__main__":
    update_player_database()