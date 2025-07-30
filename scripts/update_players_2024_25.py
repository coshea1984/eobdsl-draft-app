#!/usr/bin/env python3
"""
Update player database with latest 2024-25 FPL data
Fetches current players, teams, and transfers from official FPL API
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db
from models import Player, Team
from services.data_integrator import DataIntegrator
import logging

def update_players_database():
    """Update the database with latest 2024-25 FPL data"""
    with app.app_context():
        logging.basicConfig(level=logging.INFO)
        
        # Initialize data integrator
        integrator = DataIntegrator()
        
        print("🔄 Fetching latest 2024-25 FPL data...")
        fpl_data = integrator.get_fpl_official_data()
        
        if not fpl_data:
            print("❌ Failed to fetch FPL data")
            return False
        
        players_data = fpl_data['players']
        teams_data = fpl_data['teams']
        
        print(f"📊 Processing {len(players_data)} players and {len(teams_data)} teams...")
        
        # Update teams first
        team_mapping = {}
        for team_data in teams_data:
            team = Team.query.filter_by(name=team_data['name']).first()
            if not team:
                team = Team(
                    name=team_data['name'],
                    short_name=team_data['short_name'],
                    league='Premier League'
                )
                db.session.add(team)
                db.session.flush()  # Get ID
            
            team_mapping[team_data['name']] = team
        
        # Clear existing players to avoid duplicates
        print("🗑️ Clearing outdated player data...")
        Player.query.delete()
        
        # Add current players
        players_added = 0
        for player_data in players_data:
            team = team_mapping.get(player_data['team_name'])
            
            # Calculate adjusted rating based on FPL metrics
            rating = (player_data['total_points'] * 0.6 + 
                     player_data['form'] * 25 + 
                     player_data['selected_by_percent'] * 0.1)
            
            player = Player(
                name=player_data['name'],
                position=player_data['position'],
                team_id=team.id if team else None,
                fpl_price=player_data['fpl_price'],
                market_value=player_data['fpl_price'],  # Use FPL price as market value
                total_points=player_data['total_points'],
                points_per_game=player_data['points_per_game'],
                goals_scored=player_data['goals_scored'],
                assists=player_data['assists'],
                minutes=player_data['minutes'],
                injury_status=player_data['injury_status'],
                league='Premier League',
                season='2024-25',
                adjusted_rating=max(rating, 1.0)  # Minimum rating of 1.0
            )
            
            db.session.add(player)
            players_added += 1
        
        # Commit all changes
        db.session.commit()
        
        print(f"✅ Successfully updated database:")
        print(f"   📊 {players_added} players added")
        print(f"   🏟️ {len(teams_data)} teams updated")
        print(f"   📅 Season: 2024-25")
        print(f"   🔄 Data source: Official FPL API")
        
        return True

if __name__ == '__main__':
    success = update_players_database()
    sys.exit(0 if success else 1)