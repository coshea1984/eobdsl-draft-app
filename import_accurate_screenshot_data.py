#!/usr/bin/env python3
"""
Import accurate EOBDSL data from screenshots with comprehensive statistics
"""

import psycopg2
import os
import json
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def import_screenshot_data():
    """Import exact data from the screenshots"""
    
    # Accurate season data from screenshots
    season_data = {
        '2020/21': [
            {'name': 'Wizards of Woz', 'h2h_pos': 1, 'played': 38, 'won': 21, 'drawn': 1, 'lost': 16, 'points': 64, 'pf': 1850, 'pa': 1816, 'gd': 34, 'pf_rank': 1, 'pa_rank': 1},
            {'name': 'FC Hodspurs', 'h2h_pos': 2, 'played': 38, 'won': 18, 'drawn': 2, 'lost': 18, 'points': 56, 'pf': 1848, 'pa': 1792, 'gd': 56, 'pf_rank': 2, 'pa_rank': 2},
            {'name': 'Penandez', 'h2h_pos': 3, 'played': 38, 'won': 21, 'drawn': 2, 'lost': 15, 'points': 65, 'pf': 1807, 'pa': 1743, 'gd': 64, 'pf_rank': 3, 'pa_rank': 3},
            {'name': 'Average Team', 'h2h_pos': 4, 'played': 38, 'won': 22, 'drawn': 0, 'lost': 16, 'points': 66, 'pf': 1714, 'pa': 1669, 'gd': 45, 'pf_rank': 4, 'pa_rank': 6},
            {'name': 'CTU', 'h2h_pos': 5, 'played': 38, 'won': 20, 'drawn': 1, 'lost': 17, 'points': 61, 'pf': 1680, 'pa': 1637, 'gd': 43, 'pf_rank': 5, 'pa_rank': 8},
            {'name': 'The Spice Boys', 'h2h_pos': 6, 'played': 38, 'won': 16, 'drawn': 1, 'lost': 21, 'points': 49, 'pf': 1654, 'pa': 1731, 'gd': -77, 'pf_rank': 6, 'pa_rank': 4},
            {'name': 'Right Touch', 'h2h_pos': 7, 'played': 38, 'won': 13, 'drawn': 1, 'lost': 24, 'points': 40, 'pf': 1590, 'pa': 1658, 'gd': -68, 'pf_rank': 7, 'pa_rank': 7},
            {'name': 'LA Squirrels', 'h2h_pos': 8, 'played': 38, 'won': 17, 'drawn': 0, 'lost': 21, 'points': 51, 'pf': 1573, 'pa': 1671, 'gd': -98, 'pf_rank': 8, 'pa_rank': 5}
        ],
        '2021/22': [
            {'name': 'Wizards of Woz', 'h2h_pos': 1, 'played': 38, 'won': 18, 'drawn': 1, 'lost': 19, 'points': 55, 'pf': 1876, 'pa': 1820, 'gd': 56, 'pf_rank': 1, 'pa_rank': 2},
            {'name': 'The Spice Boys', 'h2h_pos': 2, 'played': 38, 'won': 24, 'drawn': 0, 'lost': 14, 'points': 72, 'pf': 1874, 'pa': 1693, 'gd': 181, 'pf_rank': 2, 'pa_rank': 6},
            {'name': 'CTU', 'h2h_pos': 3, 'played': 38, 'won': 23, 'drawn': 1, 'lost': 14, 'points': 70, 'pf': 1818, 'pa': 1682, 'gd': 136, 'pf_rank': 3, 'pa_rank': 8},
            {'name': 'Venk', 'h2h_pos': 4, 'played': 38, 'won': 18, 'drawn': 0, 'lost': 20, 'points': 54, 'pf': 1767, 'pa': 1820, 'gd': -53, 'pf_rank': 4, 'pa_rank': 2},
            {'name': 'Team Squirrel', 'h2h_pos': 5, 'played': 38, 'won': 19, 'drawn': 0, 'lost': 19, 'points': 57, 'pf': 1742, 'pa': 1785, 'gd': -43, 'pf_rank': 5, 'pa_rank': 5},
            {'name': 'Right Touch', 'h2h_pos': 6, 'played': 38, 'won': 18, 'drawn': 0, 'lost': 20, 'points': 54, 'pf': 1718, 'pa': 1831, 'gd': -113, 'pf_rank': 6, 'pa_rank': 1},
            {'name': 'Penandez', 'h2h_pos': 7, 'played': 38, 'won': 15, 'drawn': 1, 'lost': 22, 'points': 46, 'pf': 1693, 'pa': 1692, 'gd': 1, 'pf_rank': 7, 'pa_rank': 7},
            {'name': 'FC Hodspurs', 'h2h_pos': 8, 'played': 38, 'won': 15, 'drawn': 1, 'lost': 22, 'points': 46, 'pf': 1627, 'pa': 1792, 'gd': -165, 'pf_rank': 8, 'pa_rank': 4}
        ],
        '2022/23': [
            {'name': 'FC Hodspurs', 'h2h_pos': 1, 'played': 38, 'won': 17, 'drawn': 2, 'lost': 19, 'points': 53, 'pf': 1814, 'pa': 1768, 'gd': 46, 'pf_rank': 1, 'pa_rank': 1},
            {'name': 'CTU', 'h2h_pos': 2, 'played': 38, 'won': 22, 'drawn': 1, 'lost': 15, 'points': 67, 'pf': 1791, 'pa': 1574, 'gd': 217, 'pf_rank': 2, 'pa_rank': 6},
            {'name': 'Wizards of Woz', 'h2h_pos': 3, 'played': 38, 'won': 22, 'drawn': 1, 'lost': 15, 'points': 67, 'pf': 1717, 'pa': 1542, 'gd': 175, 'pf_rank': 3, 'pa_rank': 8},
            {'name': 'Venk', 'h2h_pos': 4, 'played': 38, 'won': 18, 'drawn': 1, 'lost': 19, 'points': 55, 'pf': 1658, 'pa': 1688, 'gd': -30, 'pf_rank': 4, 'pa_rank': 4},
            {'name': 'FC Squirrel', 'h2h_pos': 5, 'played': 38, 'won': 23, 'drawn': 1, 'lost': 14, 'points': 70, 'pf': 1637, 'pa': 1552, 'gd': 85, 'pf_rank': 5, 'pa_rank': 7},
            {'name': 'Olympique Torch', 'h2h_pos': 6, 'played': 38, 'won': 17, 'drawn': 3, 'lost': 18, 'points': 54, 'pf': 1605, 'pa': 1596, 'gd': 9, 'pf_rank': 6, 'pa_rank': 5},
            {'name': 'Right Touch', 'h2h_pos': 7, 'played': 38, 'won': 15, 'drawn': 4, 'lost': 19, 'points': 49, 'pf': 1603, 'pa': 1716, 'gd': -113, 'pf_rank': 7, 'pa_rank': 3},
            {'name': 'The Spice Boys', 'h2h_pos': 8, 'played': 38, 'won': 10, 'drawn': 3, 'lost': 25, 'points': 33, 'pf': 1358, 'pa': 1744, 'gd': -386, 'pf_rank': 8, 'pa_rank': 2}
        ],
        '2023/24': [
            {'name': 'FC Squirrel', 'h2h_pos': 1, 'played': 38, 'won': 24, 'drawn': 1, 'lost': 13, 'points': 73, 'pf': 1892, 'pa': 1696, 'gd': 196, 'pf_rank': 1, 'pa_rank': 4},
            {'name': 'FC Hodspurs', 'h2h_pos': 2, 'played': 38, 'won': 21, 'drawn': 0, 'lost': 17, 'points': 63, 'pf': 1800, 'pa': 1727, 'gd': 73, 'pf_rank': 2, 'pa_rank': 3},
            {'name': 'CTU', 'h2h_pos': 3, 'played': 38, 'won': 23, 'drawn': 0, 'lost': 15, 'points': 69, 'pf': 1796, 'pa': 1638, 'gd': 158, 'pf_rank': 3, 'pa_rank': 7},
            {'name': 'Wizards of Woz', 'h2h_pos': 4, 'played': 38, 'won': 21, 'drawn': 1, 'lost': 16, 'points': 64, 'pf': 1778, 'pa': 1666, 'gd': 112, 'pf_rank': 4, 'pa_rank': 6},
            {'name': 'Venk', 'h2h_pos': 5, 'played': 38, 'won': 14, 'drawn': 0, 'lost': 24, 'points': 42, 'pf': 1683, 'pa': 1839, 'gd': -156, 'pf_rank': 5, 'pa_rank': 1},
            {'name': 'Olympique Torch', 'h2h_pos': 6, 'played': 38, 'won': 15, 'drawn': 1, 'lost': 22, 'points': 46, 'pf': 1573, 'pa': 1667, 'gd': -94, 'pf_rank': 6, 'pa_rank': 5},
            {'name': 'The Spice Boys', 'h2h_pos': 7, 'played': 38, 'won': 14, 'drawn': 1, 'lost': 23, 'points': 43, 'pf': 1571, 'pa': 1739, 'gd': -168, 'pf_rank': 7, 'pa_rank': 2},
            {'name': 'Right Touch', 'h2h_pos': 8, 'played': 38, 'won': 18, 'drawn': 0, 'lost': 20, 'points': 54, 'pf': 1494, 'pa': 1615, 'gd': -121, 'pf_rank': 8, 'pa_rank': 8}
        ],
        '2024/25': [
            {'name': 'Right Touch', 'h2h_pos': 1, 'played': 38, 'won': 24, 'drawn': 1, 'lost': 13, 'points': 73, 'pf': 1814, 'pa': 1597, 'gd': 217, 'pf_rank': 1, 'pa_rank': 7},
            {'name': 'CTU', 'h2h_pos': 2, 'played': 38, 'won': 25, 'drawn': 0, 'lost': 13, 'points': 75, 'pf': 1774, 'pa': 1676, 'gd': 98, 'pf_rank': 2, 'pa_rank': 4},
            {'name': 'Wizards of Woz', 'h2h_pos': 3, 'played': 38, 'won': 22, 'drawn': 0, 'lost': 16, 'points': 66, 'pf': 1676, 'pa': 1502, 'gd': 174, 'pf_rank': 3, 'pa_rank': 8},
            {'name': 'FC Hodspurs', 'h2h_pos': 4, 'played': 38, 'won': 15, 'drawn': 1, 'lost': 22, 'points': 46, 'pf': 1661, 'pa': 1666, 'gd': -5, 'pf_rank': 4, 'pa_rank': 5},
            {'name': 'Olympique Torch', 'h2h_pos': 5, 'played': 38, 'won': 17, 'drawn': 3, 'lost': 18, 'points': 54, 'pf': 1632, 'pa': 1744, 'gd': -112, 'pf_rank': 5, 'pa_rank': 1},
            {'name': 'Venk', 'h2h_pos': 6, 'played': 38, 'won': 14, 'drawn': 1, 'lost': 23, 'points': 43, 'pf': 1593, 'pa': 1653, 'gd': -60, 'pf_rank': 6, 'pa_rank': 6},
            {'name': 'The Spice Boys', 'h2h_pos': 7, 'played': 38, 'won': 17, 'drawn': 0, 'lost': 21, 'points': 51, 'pf': 1574, 'pa': 1685, 'gd': -111, 'pf_rank': 7, 'pa_rank': 3},
            {'name': 'FC Squirrel', 'h2h_pos': 8, 'played': 38, 'won': 15, 'drawn': 0, 'lost': 23, 'points': 45, 'pf': 1497, 'pa': 1698, 'gd': -201, 'pf_rank': 8, 'pa_rank': 2}
        ]
    }
    
    # Calculate championships - H2H position 1 = champion
    championships = {}
    season_winners = {}
    
    for season, teams in season_data.items():
        champion = next((team for team in teams if team['h2h_pos'] == 1), None)
        if champion:
            winner_name = normalize_team_name(champion['name'])
            season_winners[season] = winner_name
            if winner_name not in championships:
                championships[winner_name] = 0
            championships[winner_name] += 1
    
    print("=== ACCURATE CHAMPIONSHIP SEQUENCE FROM SCREENSHOTS ===")
    for season in sorted(season_winners.keys()):
        print(f"{season}: {season_winners[season]}")
    
    print(f"\n=== CHAMPIONSHIP TOTALS ===")
    sorted_champs = sorted(championships.items(), key=lambda x: x[1], reverse=True)
    for team, titles in sorted_champs:
        print(f"🏆 {team}: {titles} championship{'s' if titles != 1 else ''}")
    
    # Calculate comprehensive manager statistics
    manager_stats = {}
    
    for season, teams in season_data.items():
        for team in teams:
            name = normalize_team_name(team['name'])
            if not name:
                continue
                
            if name not in manager_stats:
                manager_stats[name] = {
                    'seasons': [],
                    'total_games': 0,
                    'total_wins': 0,
                    'total_draws': 0,
                    'total_losses': 0,
                    'total_points': 0,
                    'total_pf': 0,
                    'total_pa': 0,
                    'championships': championships.get(name, 0),
                    'positions': [],
                    'luck_data': []
                }
            
            stats = manager_stats[name]
            stats['seasons'].append(season)
            stats['total_games'] += team['played']
            stats['total_wins'] += team['won']
            stats['total_draws'] += team['drawn']
            stats['total_losses'] += team['lost']
            stats['total_points'] += team['points']
            stats['total_pf'] += team['pf']
            stats['total_pa'] += team['pa']
            stats['positions'].append(team['h2h_pos'])
            
            # Calculate luck for this season
            luck_diff = team['pf_rank'] - team['h2h_pos']  # Positive = lucky
            unluck_factor = 9 - team['pa_rank']  # Higher PA rank = more unlucky
            stats['luck_data'].append({
                'season': season,
                'luck_diff': luck_diff,
                'unluck_factor': unluck_factor,
                'h2h_pos': team['h2h_pos'],
                'pf_rank': team['pf_rank'],
                'pa_rank': team['pa_rank']
            })
    
    # Calculate derived statistics
    for name, stats in manager_stats.items():
        stats['seasons_played'] = len(stats['seasons'])
        stats['avg_position'] = sum(stats['positions']) / len(stats['positions'])
        stats['best_finish'] = min(stats['positions'])
        stats['worst_finish'] = max(stats['positions'])
        stats['top_3_finishes'] = sum(1 for pos in stats['positions'] if pos <= 3)
        stats['avg_ppg'] = stats['total_points'] / stats['total_games'] if stats['total_games'] > 0 else 0
        stats['avg_pf'] = stats['total_pf'] / stats['total_games'] if stats['total_games'] > 0 else 0
        stats['avg_pa'] = stats['total_pa'] / stats['total_games'] if stats['total_games'] > 0 else 0
        stats['goal_difference'] = stats['total_pf'] - stats['total_pa']
        
        # Calculate overall luck index
        if stats['luck_data']:
            avg_luck_diff = sum(d['luck_diff'] for d in stats['luck_data']) / len(stats['luck_data'])
            avg_unluck = sum(d['unluck_factor'] for d in stats['luck_data']) / len(stats['luck_data'])
            stats['luck_index'] = (avg_luck_diff * 0.7) + (avg_unluck * 0.3) - 4.5
            stats['h2h_vs_points_diff'] = avg_luck_diff
            stats['unluck_factor'] = avg_unluck
        else:
            stats['luck_index'] = None
            stats['h2h_vs_points_diff'] = None
            stats['unluck_factor'] = None
    
    # Import to database
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Clear existing data
        cursor.execute("DELETE FROM eobdsl_season_history")
        cursor.execute("DELETE FROM eobdsl_managers")
        
        print(f"\n=== IMPORTING ACCURATE DATA ===")
        
        for name, stats in manager_stats.items():
            current_pos = None
            for season in ['2024/25', '2023/24', '2022/23']:
                season_data_entry = next((d for d in stats['luck_data'] if d['season'] == season), None)
                if season_data_entry:
                    current_pos = season_data_entry['h2h_pos']
                    break
            
            print(f"\n{name}:")
            print(f"  Championships: {stats['championships']}")
            print(f"  Seasons: {stats['seasons_played']}, Avg Pos: {stats['avg_position']:.1f}")
            print(f"  Luck Index: {stats['luck_index']:.2f}" if stats['luck_index'] else "  No luck data")
            
            # Insert manager
            cursor.execute("""
                INSERT INTO eobdsl_managers (
                    manager_name, seasons_played, total_games, total_wins, total_draws,
                    total_losses, total_points, total_points_for, total_points_against,
                    goal_difference, avg_points_per_game, avg_points_for, avg_points_against,
                    current_season_position, average_position, best_season_finish,
                    worst_season_finish, championships, top_3_finishes, luck_index,
                    h2h_vs_points_differential, unluck_factor, season_by_season_luck
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                name, stats['seasons_played'], stats['total_games'], stats['total_wins'],
                stats['total_draws'], stats['total_losses'], stats['total_points'],
                stats['total_pf'], stats['total_pa'], stats['goal_difference'],
                stats['avg_ppg'], stats['avg_pf'], stats['avg_pa'], current_pos,
                stats['avg_position'], stats['best_finish'], stats['worst_finish'],
                stats['championships'], stats['top_3_finishes'], stats['luck_index'],
                stats['h2h_vs_points_diff'], stats['unluck_factor'], 
                json.dumps(stats['luck_data']) if stats['luck_data'] else None
            ))
            
            manager_id = cursor.fetchone()[0]
            
            # Insert season history
            for luck_entry in stats['luck_data']:
                season = luck_entry['season']
                position = luck_entry['h2h_pos']
                cursor.execute("""
                    INSERT INTO eobdsl_season_history (manager_id, season, position)
                    VALUES (%s, %s, %s)
                """, (manager_id, season, position))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("Screenshot data import completed successfully!")
        
    except Exception as e:
        logger.error(f"Error importing screenshot data: {e}")
        raise

def normalize_team_name(name):
    """Normalize team names to current standards"""
    name = name.strip()
    
    # Team name mappings based on screenshots
    if name in ['Team Squirrel', 'LA Squirrels', 'FC Squirrel']:
        return 'FC Squirrel'
    elif name in ['Olympique Torch', 'Penandez']:
        return 'Olympique Torch'  
    elif name == 'FC Hodspurs':
        return 'Hodspurs'
    elif name == 'The Spice Boys':
        return 'The Spice Boys'
    elif name == 'Right Touch':
        return 'Right Touch'
    elif name == 'Wizards of Woz':
        return 'Wizards of Woz'
    elif name == 'Venk':
        return 'Venk'
    elif name == 'CTU':
        return 'CTU'
    elif name == 'Average Team':
        return None  # Skip statistical average
    
    return None

def main():
    """Main function"""
    logger.info("Starting accurate screenshot data import...")
    import_screenshot_data()

if __name__ == "__main__":
    main()