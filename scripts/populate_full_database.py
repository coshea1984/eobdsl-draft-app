#!/usr/bin/env python3
"""
Populate database with full FPL player dataset
Fetches all ~600+ players from official FPL API
"""

import requests
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db
from models import Player, Team

def fetch_and_populate_full_dataset():
    """Fetch complete FPL dataset and populate database"""
    
    with app.app_context():
        print("Fetching complete FPL dataset...")
        
        # Fetch official FPL data
        response = requests.get('https://fantasy.premierleague.com/api/bootstrap-static/', timeout=30)
        
        if response.status_code != 200:
            print(f"Error fetching FPL data: {response.status_code}")
            return
        
        data = response.json()
        
        # Process teams first
        teams_data = {}
        for team in data['teams']:
            existing_team = Team.query.filter_by(name=team['name']).first()
            if not existing_team:
                new_team = Team(
                    name=team['name'],
                    short_name=team['short_name'],
                    strength=team.get('strength', 3)
                )
                db.session.add(new_team)
                db.session.commit()
                teams_data[team['id']] = new_team.id
            else:
                teams_data[team['id']] = existing_team.id
        
        print(f"Processed {len(teams_data)} teams")
        
        # Process all players
        position_map = {1: 'GK', 2: 'DEF', 3: 'MID', 4: 'FWD'}
        players_added = 0
        players_updated = 0
        
        for player_data in data['elements']:
            player_name = f"{player_data['first_name']} {player_data['second_name']}"
            
            # Check if player exists
            existing_player = Player.query.filter_by(name=player_name).first()
            
            if existing_player:
                # Update existing player
                existing_player.position = position_map.get(player_data['element_type'], 'MID')
                existing_player.team_id = teams_data.get(player_data['team'])
                existing_player.fpl_price = player_data['now_cost'] / 10.0
                existing_player.total_points = player_data['total_points']
                existing_player.goals_scored = player_data['goals_scored']
                existing_player.assists = player_data['assists']
                existing_player.clean_sheets = player_data['clean_sheets']
                existing_player.minutes = player_data['minutes']
                existing_player.form = float(player_data['form']) if player_data['form'] else 0.0
                existing_player.selected_by_percent = float(player_data['selected_by_percent'])
                existing_player.market_value = player_data['now_cost'] / 10.0 * 10
                
                # Calculate defensive points
                position = position_map.get(player_data['element_type'], 'MID')
                if position in ['DEF', 'GK']:
                    estimated_actions = (player_data['total_points'] // 2) + player_data['clean_sheets'] * 3
                    existing_player.potential_defensive_points = max(0, int(estimated_actions / 10) * 2)
                elif position == 'MID':
                    estimated_actions = player_data['total_points'] // 3
                    existing_player.potential_defensive_points = max(0, int(estimated_actions / 12) * 2)
                else:
                    existing_player.potential_defensive_points = 0
                
                players_updated += 1
            else:
                # Create new player
                position = position_map.get(player_data['element_type'], 'MID')
                
                # Calculate defensive points
                if position in ['DEF', 'GK']:
                    estimated_actions = (player_data['total_points'] // 2) + player_data['clean_sheets'] * 3
                    defensive_points = max(0, int(estimated_actions / 10) * 2)
                elif position == 'MID':
                    estimated_actions = player_data['total_points'] // 3
                    defensive_points = max(0, int(estimated_actions / 12) * 2)
                else:
                    defensive_points = 0
                
                new_player = Player(
                    name=player_name,
                    position=position,
                    team_id=teams_data.get(player_data['team']),
                    fpl_price=player_data['now_cost'] / 10.0,
                    total_points=player_data['total_points'],
                    goals_scored=player_data['goals_scored'],
                    assists=player_data['assists'],
                    clean_sheets=player_data['clean_sheets'],
                    minutes=player_data['minutes'],
                    form=float(player_data['form']) if player_data['form'] else 0.0,
                    selected_by_percent=float(player_data['selected_by_percent']),
                    market_value=player_data['now_cost'] / 10.0 * 10,
                    potential_defensive_points=defensive_points,
                    adjusted_rating=min(99, max(1, player_data['total_points'] // 3)),
                    league='Premier League'
                )
                db.session.add(new_player)
                players_added += 1
        
        # Commit all changes
        try:
            db.session.commit()
            print(f"Successfully populated database:")
            print(f"- {players_added} new players added")
            print(f"- {players_updated} existing players updated")
            print(f"- Total players in database: {Player.query.count()}")
            print(f"- Total teams in database: {Team.query.count()}")
        except Exception as e:
            db.session.rollback()
            print(f"Error committing to database: {e}")

if __name__ == "__main__":
    fetch_and_populate_full_dataset()