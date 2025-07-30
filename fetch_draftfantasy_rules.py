#!/usr/bin/env python3
"""
DraftFantasyFootball.co.uk Rules Scraper

This script scrapes the scoring rules from DraftFantasyFootball.co.uk
and saves them as a JSON file for use in the EOBDSL Draft App.
"""

import requests
from bs4 import BeautifulSoup
import json
import re
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def scrape_draftfantasy_rules():
    """
    Scrape scoring rules from DraftFantasyFootball.co.uk/rules
    """
    url = "https://draftfantasyfootball.co.uk/rules"
    
    # Browser-style headers to avoid blocking
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    try:
        logger.info(f"Fetching rules from {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Initialize scoring rules dictionary
        scoring_rules = {}
        
        # Look for common scoring table patterns
        tables = soup.find_all('table')
        scoring_sections = soup.find_all(['div', 'section'], class_=re.compile(r'scor|rule|point', re.I))
        
        logger.info(f"Found {len(tables)} tables and {len(scoring_sections)} scoring sections")
        
        # Parse tables for scoring information
        for table in tables:
            rows = table.find_all('tr')
            for row in rows[1:]:  # Skip header row
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    action = cells[0].get_text(strip=True).lower()
                    try:
                        points = int(re.search(r'[+-]?\d+', cells[1].get_text(strip=True)).group())
                        
                        # Normalize action names
                        normalized_action = normalize_action_name(action)
                        if normalized_action:
                            scoring_rules[normalized_action] = points
                            logger.info(f"Found rule: {normalized_action} = {points}")
                    except (ValueError, AttributeError):
                        continue
        
        # Look for text-based scoring rules if tables don't provide enough
        if len(scoring_rules) < 5:  # If we didn't find many rules in tables
            text_content = soup.get_text()
            scoring_rules.update(parse_text_scoring_rules(text_content))
        
        # Add default rules if not found
        if not scoring_rules:
            logger.warning("No scoring rules found, using defaults")
            scoring_rules = get_default_scoring_rules()
        
        logger.info(f"Extracted {len(scoring_rules)} scoring rules")
        return scoring_rules
        
    except requests.RequestException as e:
        logger.error(f"Error fetching rules: {e}")
        logger.info("Using default scoring rules")
        return get_default_scoring_rules()

def normalize_action_name(action):
    """
    Normalize action names to consistent format
    """
    action = action.lower().strip()
    
    # Goal scoring patterns
    if 'goal' in action:
        if 'forward' in action or 'striker' in action:
            return 'goal_forward'
        elif 'midfield' in action:
            return 'goal_midfielder'
        elif 'defend' in action or 'defender' in action:
            return 'goal_defender'
        elif 'goalkeep' in action:
            return 'goal_goalkeeper'
        else:
            return 'goal_general'
    
    # Assist patterns
    if 'assist' in action:
        return 'assist'
    
    # Clean sheet patterns
    if 'clean sheet' in action:
        if 'defend' in action or 'defender' in action:
            return 'clean_sheet_defender'
        elif 'goalkeep' in action:
            return 'clean_sheet_goalkeeper'
        else:
            return 'clean_sheet_general'
    
    # Card patterns
    if 'yellow' in action and 'card' in action:
        return 'yellow_card'
    if 'red' in action and 'card' in action:
        return 'red_card'
    
    # Minutes patterns
    if 'minute' in action:
        if '60' in action or 'full' in action:
            return 'minutes_played_60_plus'
        else:
            return 'minutes_played_0_59'
    
    # Save patterns
    if 'save' in action:
        if 'penalty' in action:
            return 'penalty_save'
        else:
            return 'saves_general'
    
    # Own goal
    if 'own goal' in action:
        return 'own_goal'
    
    # Penalty miss
    if 'penalty' in action and ('miss' in action or 'saved' in action):
        return 'penalty_miss'
    
    return None

def parse_text_scoring_rules(text):
    """
    Parse scoring rules from plain text content
    """
    rules = {}
    
    # Common patterns for scoring rules
    patterns = [
        (r'goal.*?forward.*?(\d+)', 'goal_forward'),
        (r'goal.*?midfield.*?(\d+)', 'goal_midfielder'),
        (r'goal.*?defend.*?(\d+)', 'goal_defender'),
        (r'assist.*?(\d+)', 'assist'),
        (r'clean sheet.*?defend.*?(\d+)', 'clean_sheet_defender'),
        (r'clean sheet.*?goalkeep.*?(\d+)', 'clean_sheet_goalkeeper'),
        (r'yellow card.*?-(\d+)', 'yellow_card'),
        (r'red card.*?-(\d+)', 'red_card'),
        (r'minutes.*?60.*?(\d+)', 'minutes_played_60_plus'),
        (r'minutes.*?(\d+)', 'minutes_played_0_59'),
    ]
    
    text_lower = text.lower()
    
    for pattern, rule_name in patterns:
        match = re.search(pattern, text_lower)
        if match:
            points = int(match.group(1))
            if 'yellow' in rule_name or 'red' in rule_name:
                points = -points  # Cards are negative
            rules[rule_name] = points
    
    return rules

def get_default_scoring_rules():
    """
    Return default Fantasy Premier League style scoring rules
    """
    return {
        "goal_forward": 4,
        "goal_midfielder": 5,
        "goal_defender": 6,
        "goal_goalkeeper": 6,
        "assist": 3,
        "clean_sheet_defender": 4,
        "clean_sheet_goalkeeper": 4,
        "clean_sheet_midfielder": 1,
        "yellow_card": -1,
        "red_card": -3,
        "own_goal": -2,
        "penalty_miss": -2,
        "penalty_save": 5,
        "saves_general": 1,  # Per 3 saves
        "minutes_played_0_59": 1,
        "minutes_played_60_plus": 2,
        "bonus_points": 1,  # Per bonus point awarded
    }

def save_scoring_rules(rules, filename="draftfantasy_rules.json"):
    """
    Save scoring rules to JSON file
    """
    try:
        with open(filename, 'w') as f:
            json.dump(rules, f, indent=2)
        logger.info(f"Scoring rules saved to {filename}")
        return True
    except Exception as e:
        logger.error(f"Error saving rules: {e}")
        return False

def load_scoring_rules(filename="draftfantasy_rules.json"):
    """
    Load scoring rules from JSON file
    """
    try:
        with open(filename, 'r') as f:
            rules = json.load(f)
        logger.info(f"Scoring rules loaded from {filename}")
        return rules
    except FileNotFoundError:
        logger.warning(f"Rules file {filename} not found, using defaults")
        return get_default_scoring_rules()
    except Exception as e:
        logger.error(f"Error loading rules: {e}")
        return get_default_scoring_rules()

def calculate_projected_points(player_stats, scoring_rules):
    """
    Calculate projected fantasy points for a player based on their stats
    """
    points = 0
    
    # Goals (position-based scoring)
    goals = player_stats.get('goals_scored', 0)
    position = player_stats.get('position', '').upper()
    
    if goals > 0:
        if position == 'FWD':
            points += goals * scoring_rules.get('goal_forward', 4)
        elif position == 'MID':
            points += goals * scoring_rules.get('goal_midfielder', 5)
        elif position == 'DEF':
            points += goals * scoring_rules.get('goal_defender', 6)
        elif position == 'GK':
            points += goals * scoring_rules.get('goal_goalkeeper', 6)
    
    # Assists
    assists = player_stats.get('assists', 0)
    points += assists * scoring_rules.get('assist', 3)
    
    # Clean sheets (position-based)
    clean_sheets = player_stats.get('clean_sheets', 0)
    if clean_sheets > 0:
        if position in ['DEF', 'GK']:
            if position == 'GK':
                points += clean_sheets * scoring_rules.get('clean_sheet_goalkeeper', 4)
            else:
                points += clean_sheets * scoring_rules.get('clean_sheet_defender', 4)
        elif position == 'MID':
            points += clean_sheets * scoring_rules.get('clean_sheet_midfielder', 1)
    
    # Cards (negative points)
    yellow_cards = player_stats.get('yellow_cards', 0)
    red_cards = player_stats.get('red_cards', 0)
    points += yellow_cards * scoring_rules.get('yellow_card', -1)
    points += red_cards * scoring_rules.get('red_card', -3)
    
    # Minutes played
    appearances = player_stats.get('appearances', 0)
    minutes = player_stats.get('minutes', 0)
    avg_minutes = minutes / appearances if appearances > 0 else 0
    
    if avg_minutes >= 60:
        points += appearances * scoring_rules.get('minutes_played_60_plus', 2)
    elif avg_minutes > 0:
        points += appearances * scoring_rules.get('minutes_played_0_59', 1)
    
    # Bonus points
    bonus = player_stats.get('bonus', 0)
    points += bonus * scoring_rules.get('bonus_points', 1)
    
    # Goalkeeper-specific scoring
    if position == 'GK':
        saves = player_stats.get('saves', 0)
        # 1 point per 3 saves (rounded down)
        points += (saves // 3) * scoring_rules.get('saves_general', 1)
        
        penalty_saves = player_stats.get('penalty_saves', 0)
        points += penalty_saves * scoring_rules.get('penalty_save', 5)
    
    # Own goals and penalty misses (if available)
    own_goals = player_stats.get('own_goals', 0)
    points += own_goals * scoring_rules.get('own_goal', -2)
    
    penalty_misses = player_stats.get('penalty_misses', 0)
    points += penalty_misses * scoring_rules.get('penalty_miss', -2)
    
    return max(0, points)  # Ensure non-negative points

def main():
    """
    Main function to scrape and save scoring rules
    """
    print("🏈 EOBDSL Draft App - DraftFantasyFootball.co.uk Rules Scraper")
    print("=" * 60)
    
    # Scrape the rules
    scoring_rules = scrape_draftfantasy_rules()
    
    # Display found rules
    print("\n📋 Scoring Rules Found:")
    print("-" * 30)
    for rule, points in sorted(scoring_rules.items()):
        print(f"{rule.replace('_', ' ').title()}: {points:+d} points")
    
    # Save to JSON
    if save_scoring_rules(scoring_rules):
        print(f"\n✅ Rules saved to draftfantasy_rules.json")
    else:
        print(f"\n❌ Failed to save rules")
    
    # Test the calculator with sample data
    print("\n🧮 Testing Point Calculator:")
    print("-" * 30)
    
    sample_player = {
        'position': 'MID',
        'goals_scored': 5,
        'assists': 8,
        'clean_sheets': 3,
        'yellow_cards': 2,
        'red_cards': 0,
        'appearances': 30,
        'minutes': 2400,
        'bonus': 12
    }
    
    projected_points = calculate_projected_points(sample_player, scoring_rules)
    print(f"Sample midfielder with 5 goals, 8 assists: {projected_points} projected points")
    
    print("\n🚀 Integration ready for EOBDSL Draft App!")

if __name__ == "__main__":
    main()