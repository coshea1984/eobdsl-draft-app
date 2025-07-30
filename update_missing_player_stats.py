#!/usr/bin/env python3
"""
Update missing player statistics using European league data
"""

import os
import pandas as pd
import logging
from sqlalchemy import create_engine
from models import Player, Team, db
from main import app

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_european_data():
    """Load European league data from CSV files"""
    european_data = {}
    
    # Load combined European data
    if os.path.exists('understat_combined_european.csv'):
        logger.info("Loading combined European data...")
        df = pd.read_csv('understat_combined_european.csv')
        for _, row in df.iterrows():
            player_name = row.get('player_name', '').strip()
            if player_name:
                european_data[player_name.lower()] = row.to_dict()
        logger.info(f"Loaded {len(european_data)} players from European data")
    
    return european_data

def calculate_epl_equivalent_stats(european_stats, position):
    """Calculate EPL equivalent stats from European league performance"""
    
    # League strength coefficients (relative to EPL = 1.0)
    league_coefficients = {
        'Bundesliga': 0.95,
        'Serie A': 0.90,
        'La Liga': 0.95,
        'Ligue 1': 0.85,
        'EPL': 1.0,
        'Premier League': 1.0
    }
    
    league = european_stats.get('league', 'Unknown')
    coefficient = league_coefficients.get(league, 0.85)
    
    # Base stats from European performance
    goals = int(european_stats.get('goals', 0))
    assists = int(european_stats.get('assists', 0))
    games = int(european_stats.get('games', 0))
    minutes = int(european_stats.get('time', 0))
    yellow_cards = int(european_stats.get('yellow_cards', 0))
    red_cards = int(european_stats.get('red_cards', 0))
    
    # Calculate EPL-adjusted stats
    epl_goals = round(goals * coefficient)
    epl_assists = round(assists * coefficient)
    epl_appearances = games
    epl_minutes = minutes
    
    # Estimate other stats based on position and performance
    if position in ['GK', 'DEF']:
        clean_sheets = max(0, round(games * 0.4))  # 40% clean sheet rate
        bonus_points = round((epl_goals * 2 + epl_assists + clean_sheets * 0.5))
    elif position == 'MID':
        clean_sheets = max(0, round(games * 0.35))  # 35% clean sheet rate
        bonus_points = round((epl_goals * 1.5 + epl_assists * 1.2))
    else:  # FWD
        clean_sheets = max(0, round(games * 0.3))   # 30% clean sheet rate
        bonus_points = round((epl_goals * 1.8 + epl_assists * 0.8))
    
    # Calculate performance metrics
    if games > 0:
        goals_per_game = epl_goals / games
        assists_per_game = epl_assists / games
        form_rating = round((goals_per_game + assists_per_game) * 10 + 5, 1)  # Base 5.0 + performance
        ict_index = round(goals_per_game * 120 + assists_per_game * 100 + clean_sheets * 10, 1)
        points_per_game = round((epl_goals * 4 + epl_assists * 3 + bonus_points) / games, 1)
    else:
        form_rating = 5.0
        ict_index = 0.0
        points_per_game = 0.0
    
    return {
        'goals_scored': epl_goals,
        'assists': epl_assists,
        'appearances': epl_appearances,
        'minutes': epl_minutes,
        'clean_sheets': clean_sheets,
        'yellow_cards': yellow_cards,
        'red_cards': red_cards,
        'bonus': bonus_points,
        'form': min(form_rating, 10.0),  # Cap at 10.0
        'ict_index': ict_index,
        'points_per_game': points_per_game,
        'total_points': round((epl_goals * 4 + epl_assists * 3 + bonus_points)),
        'expected_goals': float(european_stats.get('xG', 0)) * coefficient,
        'expected_assists': float(european_stats.get('xA', 0)) * coefficient,
        'league_source': league,
        'coefficient_used': coefficient
    }

def update_player_with_stats(player, calculated_stats):
    """Update a player object with calculated statistics"""
    
    # Update basic stats
    player.goals_scored = calculated_stats['goals_scored']
    player.assists = calculated_stats['assists']
    player.appearances = calculated_stats['appearances']
    player.minutes = calculated_stats['minutes']
    player.clean_sheets = calculated_stats['clean_sheets']
    player.yellow_cards = calculated_stats['yellow_cards']
    player.red_cards = calculated_stats['red_cards']
    player.bonus = calculated_stats['bonus']
    
    # Update performance metrics
    player.form = calculated_stats['form']
    player.points_per_game = calculated_stats['points_per_game']
    player.total_points = calculated_stats['total_points']
    
    # Update advanced stats if they exist as attributes
    if hasattr(player, 'ict_index'):
        player.ict_index = calculated_stats['ict_index']
    if hasattr(player, 'expected_goals'):
        player.expected_goals = calculated_stats['expected_goals']
    if hasattr(player, 'expected_assists'):
        player.expected_assists = calculated_stats['expected_assists']
    
    # Add some ICT component estimates
    if hasattr(player, 'influence'):
        player.influence = calculated_stats['ict_index'] * 0.4
    if hasattr(player, 'creativity'):
        player.creativity = calculated_stats['ict_index'] * 0.35
    if hasattr(player, 'threat'):
        player.threat = calculated_stats['ict_index'] * 0.25

def main():
    """Main function to update missing player stats"""
    
    with app.app_context():
        logger.info("Starting player stats update process...")
        
        # Load European data
        european_data = load_european_data()
        if not european_data:
            logger.error("No European data found. Please ensure understat_combined_european.csv exists.")
            return
        
        # Get all players with missing data
        players = Player.query.all()
        updated_count = 0
        matched_count = 0
        
        for player in players:
            # Check if player has minimal FPL data
            has_fpl_data = (
                getattr(player, 'total_points', 0) > 0 or 
                getattr(player, 'appearances', 0) > 0 or 
                getattr(player, 'goals_scored', 0) > 0 or
                getattr(player, 'assists', 0) > 0
            )
            
            if not has_fpl_data:
                # Try to find player in European data
                player_name_lower = player.name.lower()
                
                # Direct name match first
                european_stats = european_data.get(player_name_lower)
                
                # If no direct match, try partial matching
                if not european_stats:
                    for euro_name, euro_data in european_data.items():
                        if (player_name_lower in euro_name or 
                            euro_name in player_name_lower or
                            # Handle common name variations
                            player_name_lower.replace(' ', '') == euro_name.replace(' ', '')):
                            european_stats = euro_data
                            logger.info(f"Partial match found: {player.name} -> {euro_name}")
                            break
                
                if european_stats:
                    # Calculate EPL equivalent stats
                    calculated_stats = calculate_epl_equivalent_stats(european_stats, player.position)
                    
                    # Update player with calculated stats
                    update_player_with_stats(player, calculated_stats)
                    
                    matched_count += 1
                    updated_count += 1
                    
                    logger.info(f"Updated {player.name} ({player.position}) with {calculated_stats['league_source']} data: "
                              f"{calculated_stats['goals_scored']}G {calculated_stats['assists']}A in {calculated_stats['appearances']} games")
                else:
                    logger.warning(f"No European data found for {player.name} ({player.position})")
        
        # Commit all changes
        try:
            db.session.commit()
            logger.info(f"Successfully updated {updated_count} players with European league data")
            logger.info(f"Found European matches for {matched_count} players")
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error committing changes: {e}")

if __name__ == '__main__':
    main()