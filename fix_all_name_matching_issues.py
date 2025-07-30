#!/usr/bin/env python3
"""
Fix all name matching issues between FPL players and European data
"""

import os
import pandas as pd
import psycopg2
import logging
import re
from difflib import SequenceMatcher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def normalize_name(name):
    """Normalize player names for better matching"""
    if not name or pd.isna(name):
        return ""
    
    # Convert to lowercase and remove extra spaces
    name = str(name).lower().strip()
    
    # Remove accents and special characters
    name = re.sub(r'[àáâãäå]', 'a', name)
    name = re.sub(r'[èéêë]', 'e', name)
    name = re.sub(r'[ìíîï]', 'i', name)
    name = re.sub(r'[òóôõö]', 'o', name)
    name = re.sub(r'[ùúûü]', 'u', name)
    name = re.sub(r'[ýÿ]', 'y', name)
    name = re.sub(r'[ñ]', 'n', name)
    name = re.sub(r'[ç]', 'c', name)
    name = re.sub(r'[ß]', 'ss', name)
    name = re.sub(r'[ø]', 'o', name)
    name = re.sub(r'[æ]', 'ae', name)
    name = re.sub(r'[š]', 's', name)
    name = re.sub(r'[ž]', 'z', name)
    name = re.sub(r'[č]', 'c', name)
    name = re.sub(r'[ć]', 'c', name)
    name = re.sub(r'[đ]', 'd', name)
    name = re.sub(r'[ğ]', 'g', name)
    name = re.sub(r'[ı]', 'i', name)
    name = re.sub(r'[ş]', 's', name)
    name = re.sub(r'[ö]', 'o', name)
    name = re.sub(r'[ü]', 'u', name)
    
    # Remove common prefixes/suffixes
    name = re.sub(r'\b(jr|sr|ii|iii)\b', '', name)
    
    # Remove extra spaces and punctuation
    name = re.sub(r'[^\w\s]', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    
    return name

def get_name_variations(name):
    """Generate common name variations"""
    variations = set()
    
    if not name:
        return variations
    
    normalized = normalize_name(name)
    variations.add(normalized)
    
    # Split into parts
    parts = normalized.split()
    if len(parts) >= 2:
        # First name + Last name
        variations.add(f"{parts[0]} {parts[-1]}")
        # Last name + First name
        variations.add(f"{parts[-1]} {parts[0]}")
        # Just last name
        variations.add(parts[-1])
        # Just first name
        variations.add(parts[0])
        
        # Middle name combinations
        if len(parts) >= 3:
            variations.add(f"{parts[0]} {parts[1]}")
            variations.add(f"{parts[1]} {parts[-1]}")
    
    # Remove spaces for exact matching
    variations.add(normalized.replace(' ', ''))
    
    return variations

def similarity_score(a, b):
    """Calculate similarity between two strings"""
    return SequenceMatcher(None, normalize_name(a), normalize_name(b)).ratio()

def get_db_connection():
    return psycopg2.connect(os.environ.get('DATABASE_URL'))

def load_european_data():
    """Load and index European data for fast lookups"""
    if not os.path.exists('understat_combined_european.csv'):
        logger.error("European data file not found")
        return {}
    
    df = pd.read_csv('understat_combined_european.csv')
    european_index = {}
    
    for _, row in df.iterrows():
        player_name = str(row.get('player_name', '')).strip()
        if not player_name:
            continue
            
        # Create variations for this European player
        variations = get_name_variations(player_name)
        
        player_data = {
            'original_name': player_name,
            'goals': int(row.get('goals', 0)),
            'assists': int(row.get('assists', 0)),
            'games': int(row.get('games', 0)),
            'time': int(row.get('time', 0)),
            'xG': float(row.get('xG', 0)),
            'xA': float(row.get('xA', 0)),
            'yellow_cards': int(row.get('yellow_cards', 0)),
            'red_cards': int(row.get('red_cards', 0)),
            'league': str(row.get('league', 'Unknown'))
        }
        
        # Index by all variations
        for variation in variations:
            if variation not in european_index:
                european_index[variation] = []
            european_index[variation].append(player_data)
    
    logger.info(f"Loaded {len(df)} European players with {len(european_index)} name variations")
    return european_index

def find_best_match(player_name, european_index):
    """Find the best match for a player in European data"""
    if not player_name:
        return None
    
    player_variations = get_name_variations(player_name)
    
    # Direct match first
    for variation in player_variations:
        if variation in european_index:
            return european_index[variation][0]  # Return first match
    
    # Similarity matching for partial matches
    best_match = None
    best_score = 0.75  # Minimum similarity threshold
    
    for euro_variation, players in european_index.items():
        for player_var in player_variations:
            score = similarity_score(player_var, euro_variation)
            if score > best_score:
                best_match = players[0]
                best_score = score
                logger.info(f"Similarity match: {player_name} -> {players[0]['original_name']} (score: {score:.2f})")
    
    return best_match

def calculate_epl_stats(euro_data, position):
    """Calculate EPL equivalent stats"""
    coefficients = {
        'bundesliga': 0.95,
        'serie': 0.90,
        'la': 0.95,
        'ligue': 0.85
    }
    
    league = euro_data['league'].lower()
    coeff = coefficients.get(league, 0.85)
    
    goals = round(euro_data['goals'] * coeff)
    assists = round(euro_data['assists'] * coeff)
    games = euro_data['games']
    minutes = euro_data['time']
    
    # Position-based calculations
    if position in ['GK', 'DEF']:
        clean_sheets = max(0, round(games * 0.4))
    elif position == 'MID':
        clean_sheets = max(0, round(games * 0.35))
    else:  # FWD
        clean_sheets = max(0, round(games * 0.3))
    
    # Performance metrics
    if games > 0:
        form = min(round((goals + assists) / games * 10 + 5, 1), 10.0)
        ppg = round((goals * 4 + assists * 3 + clean_sheets * 4) / games, 1)
        total_points = goals * 4 + assists * 3 + clean_sheets * 4
        ict = round((goals + assists) * 60 + clean_sheets * 20, 1)
    else:
        form = 5.0
        ppg = 0.0
        total_points = 0
        ict = 0.0
    
    return {
        'goals_scored': goals,
        'assists': assists,
        'minutes': minutes,
        'clean_sheets': clean_sheets,
        'yellow_cards': euro_data['yellow_cards'],
        'red_cards': euro_data['red_cards'],
        'form': form,
        'points_per_game': ppg,
        'total_points': total_points,
        'ict_index': ict,
        'expected_goals': euro_data['xG'] * coeff,
        'expected_assists': euro_data['xA'] * coeff,
        'bonus': max(0, round((goals + assists) * 1.5)),
        'coefficient': coeff,
        'source_league': euro_data['league']
    }

def main():
    """Main function to fix all name matching issues"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Load European data with indexed variations
    european_index = load_european_data()
    if not european_index:
        return
    
    try:
        # Get all players with missing or minimal data
        cursor.execute("""
            SELECT id, name, position 
            FROM player 
            WHERE (total_points IS NULL OR total_points <= 10)
            AND (goals_scored IS NULL OR goals_scored <= 1)
            AND (assists IS NULL OR assists <= 1)
            ORDER BY name
        """)
        
        players = cursor.fetchall()
        logger.info(f"Found {len(players)} players with missing/minimal data")
        
        updated_count = 0
        matched_count = 0
        
        for player_id, name, position in players:
            # Find best match in European data
            euro_match = find_best_match(name, european_index)
            
            if euro_match:
                # Calculate EPL equivalent stats
                stats = calculate_epl_stats(euro_match, position)
                
                # Update player
                cursor.execute("""
                    UPDATE player SET
                        goals_scored = %s,
                        assists = %s,
                        minutes = %s,
                        clean_sheets = %s,
                        yellow_cards = %s,
                        red_cards = %s,
                        form = %s,
                        points_per_game = %s,
                        total_points = %s,
                        ict_index = %s,
                        expected_goals = %s,
                        expected_assists = %s,
                        bonus = %s,
                        influence = %s,
                        creativity = %s,
                        threat = %s
                    WHERE id = %s
                """, (
                    stats['goals_scored'],
                    stats['assists'],
                    stats['minutes'],
                    stats['clean_sheets'],
                    stats['yellow_cards'],
                    stats['red_cards'],
                    stats['form'],
                    stats['points_per_game'],
                    stats['total_points'],
                    stats['ict_index'],
                    stats['expected_goals'],
                    stats['expected_assists'],
                    stats['bonus'],
                    stats['ict_index'] * 0.4,   # influence
                    stats['ict_index'] * 0.35,  # creativity
                    stats['ict_index'] * 0.25,  # threat
                    player_id
                ))
                
                matched_count += 1
                updated_count += 1
                
                logger.info(f"Updated {name} -> {euro_match['original_name']}: "
                          f"{stats['goals_scored']}G {stats['assists']}A from {stats['source_league']} "
                          f"(coeff: {stats['coefficient']})")
            else:
                logger.debug(f"No European match found for {name} ({position})")
        
        conn.commit()
        logger.info(f"Successfully updated {updated_count} players")
        logger.info(f"Found European matches for {matched_count} players")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error updating players: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    main()