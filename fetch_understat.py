#!/usr/bin/env python3
"""
Understat data fetcher for European league player statistics
Fetches xG, xA, goals, assists and other advanced metrics
"""

import asyncio
import aiohttp
from understat import Understat
import pandas as pd
import logging
from datetime import datetime
import os

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def get_understat_players(league="Bundesliga", season=2023):
    """
    Fetch player data from Understat for a specific league and season
    
    Args:
        league (str): League name (e.g., "Bundesliga", "Serie_A", "La_liga", "Ligue_1")
        season (int): Season year (e.g., 2023)
        
    Returns:
        str: Path to saved CSV file
    """
    try:
        async with aiohttp.ClientSession() as session:
            understat = Understat(session)
            
            logging.info(f"Fetching {league} {season} player data from Understat...")
            players = await understat.get_league_players(league, season)
            
            if not players:
                logging.warning(f"No players found for {league} {season}")
                return None
            
            processed = []
            for p in players:
                try:
                    processed.append({
                        "player_name": p.get("player_name", "Unknown"),
                        "team": p.get("team_title", "Unknown"),
                        "position": p.get("position", "Unknown"),
                        "xG": float(p.get("xG", 0)),
                        "xA": float(p.get("xA", 0)),
                        "goals": int(p.get("goals", 0)),
                        "assists": int(p.get("assists", 0)),
                        "shots": int(p.get("shots", 0)),
                        "key_passes": int(p.get("key_passes", 0)),
                        "minutes": int(p.get("time", 0)),
                        "yellow_cards": int(p.get("yellow_cards", 0)),
                        "red_cards": int(p.get("red_cards", 0)),
                        "npg": int(p.get("npg", 0)),  # Non-penalty goals
                        "npxG": float(p.get("npxG", 0)),  # Non-penalty xG
                        "xGChain": float(p.get("xGChain", 0)),
                        "xGBuildup": float(p.get("xGBuildup", 0))
                    })
                except (ValueError, TypeError) as e:
                    logging.warning(f"Error processing player {p.get('player_name', 'Unknown')}: {e}")
                    continue
            
            if not processed:
                logging.error(f"No valid player data processed for {league} {season}")
                return None
            
            # Create DataFrame
            df = pd.DataFrame(processed)
            
            # Sort by xG descending
            df = df.sort_values('xG', ascending=False)
            
            # Create filename
            filename = f"understat_{league.lower()}_{season}.csv"
            
            # Save to CSV
            df.to_csv(filename, index=False)
            
            logging.info(f"Successfully saved {len(processed)} players to {filename}")
            
            # Print summary statistics
            print(f"\n=== {league} {season} Understat Data ===")
            print(f"Players processed: {len(processed)}")
            print(f"Total goals: {df['goals'].sum()}")
            print(f"Total xG: {df['xG'].sum():.1f}")
            print(f"Total assists: {df['assists'].sum()}")
            print(f"Total xA: {df['xA'].sum():.1f}")
            print(f"\nTop 5 players by xG:")
            top_xg = df.head(5)
            for idx, player in top_xg.iterrows():
                print(f"  {player['player_name']} ({player['team']}): {player['xG']:.2f} xG, {player['goals']} goals")
            
            return filename
            
    except Exception as e:
        logging.error(f"Error fetching Understat data: {e}")
        return None

async def fetch_multiple_leagues(season=2023):
    """
    Fetch data from multiple European leagues
    
    Args:
        season (int): Season year
        
    Returns:
        list: List of saved CSV file paths
    """
    leagues = [
        "Bundesliga",
        "Serie_A", 
        "La_liga",
        "Ligue_1"
    ]
    
    results = []
    
    for league in leagues:
        try:
            logging.info(f"Processing {league}...")
            filename = await get_understat_players(league, season)
            if filename:
                results.append(filename)
            
            # Small delay between requests to be respectful
            await asyncio.sleep(2)
            
        except Exception as e:
            logging.error(f"Error processing {league}: {e}")
            continue
    
    return results

def combine_league_data(csv_files, output_filename="understat_combined_european.csv"):
    """
    Combine multiple league CSV files into one
    
    Args:
        csv_files (list): List of CSV file paths
        output_filename (str): Output combined CSV filename
        
    Returns:
        str: Path to combined CSV file
    """
    try:
        combined_df = pd.DataFrame()
        
        for csv_file in csv_files:
            if os.path.exists(csv_file):
                df = pd.read_csv(csv_file)
                
                # Add league column based on filename
                league_name = csv_file.split('_')[1].replace('.csv', '')
                df['league'] = league_name
                
                combined_df = pd.concat([combined_df, df], ignore_index=True)
                logging.info(f"Added {len(df)} players from {csv_file}")
        
        if not combined_df.empty:
            # Sort by xG descending
            combined_df = combined_df.sort_values('xG', ascending=False)
            
            # Save combined file
            combined_df.to_csv(output_filename, index=False)
            
            logging.info(f"Combined data saved to {output_filename}")
            logging.info(f"Total players: {len(combined_df)}")
            
            return output_filename
        else:
            logging.error("No data to combine")
            return None
            
    except Exception as e:
        logging.error(f"Error combining data: {e}")
        return None

async def main():
    """Main execution function"""
    
    if len(os.sys.argv) > 1:
        mode = os.sys.argv[1].lower()
        
        if mode == "single":
            # Single league test
            league = os.sys.argv[2] if len(os.sys.argv) > 2 else "Bundesliga"
            season = int(os.sys.argv[3]) if len(os.sys.argv) > 3 else 2023
            await get_understat_players(league, season)
            
        elif mode == "all":
            # All European leagues
            season = int(os.sys.argv[2]) if len(os.sys.argv) > 2 else 2023
            csv_files = await fetch_multiple_leagues(season)
            
            if csv_files:
                combined_file = combine_league_data(csv_files)
                if combined_file:
                    print(f"\nAll European leagues data combined in: {combined_file}")
            else:
                print("No data was successfully fetched")
        else:
            print("Invalid mode. Use 'single' or 'all'")
    else:
        # Default: Bundesliga 2023
        print("Usage:")
        print("  python fetch_understat.py single [league] [season]")
        print("  python fetch_understat.py all [season]")
        print("\nRunning default: Bundesliga 2023")
        await get_understat_players("Bundesliga", 2023)

if __name__ == "__main__":
    import sys
    os.sys = sys
    asyncio.run(main())