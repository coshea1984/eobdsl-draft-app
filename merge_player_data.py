import pandas as pd
import json
from difflib import get_close_matches

def load_fpl_players(fpl_path='fpl_data.json'):
    with open(fpl_path, 'r') as f:
        fpl_data = json.load(f)
    players = fpl_data['elements']
    fpl_df = pd.DataFrame(players)
    fpl_df['name'] = fpl_df['first_name'] + ' ' + fpl_df['second_name']
    return fpl_df[['id', 'name', 'team', 'element_type', 'now_cost', 'total_points']]

def merge_external_stats(fpl_df, understat_csv, transfermarkt_csv):
    understat_df = pd.read_csv(understat_csv)
    transfermarkt_df = pd.read_csv(transfermarkt_csv)
    
    print(f"Understat columns: {list(understat_df.columns)}")
    print(f"Transfermarkt columns: {list(transfermarkt_df.columns)}")
    
    # Check for player name columns and adjust accordingly
    understat_name_col = None
    transfermarkt_name_col = None
    
    # Find the right name column for understat
    for col in understat_df.columns:
        if 'player' in col.lower() or 'name' in col.lower():
            understat_name_col = col
            break
    
    # Find the right name column for transfermarkt
    for col in transfermarkt_df.columns:
        if 'player' in col.lower() or 'name' in col.lower():
            transfermarkt_name_col = col
            break
    
    if understat_name_col:
        understat_df['match_name'] = understat_df[understat_name_col].apply(lambda x: get_close_matches(str(x), fpl_df['name'].tolist(), n=1, cutoff=0.8)[0] if get_close_matches(str(x), fpl_df['name'].tolist(), n=1, cutoff=0.8) else None)
        merged = fpl_df.merge(understat_df, left_on='name', right_on='match_name', how='left')
    else:
        merged = fpl_df.copy()
    
    if transfermarkt_name_col:
        transfermarkt_df['match_name_tm'] = transfermarkt_df[transfermarkt_name_col].apply(lambda x: get_close_matches(str(x), fpl_df['name'].tolist(), n=1, cutoff=0.8)[0] if get_close_matches(str(x), fpl_df['name'].tolist(), n=1, cutoff=0.8) else None)
        merged = merged.merge(transfermarkt_df, left_on='name', right_on='match_name_tm', how='left', suffixes=('_understat', '_tm'))

    # Clean up and select important columns
    important_cols = ['name', 'team', 'element_type', 'now_cost', 'total_points']
    
    # Add understat stats if available
    if understat_name_col and any('goals' in col.lower() for col in understat_df.columns):
        for col in understat_df.columns:
            if any(stat in col.lower() for stat in ['goals', 'assists', 'xg', 'xa']):
                if col in merged.columns:
                    important_cols.append(col)
    
    # Add transfermarkt stats if available  
    if transfermarkt_name_col:
        for col in transfermarkt_df.columns:
            if any(stat in col.lower() for stat in ['value', 'market', 'injury']):
                if col in merged.columns:
                    important_cols.append(col)
    
    # Keep only available columns
    available_cols = [col for col in important_cols if col in merged.columns]
    final_df = merged[available_cols]
    
    final_df.to_csv('ranked_players.csv', index=False)
    print(f"Saved merged player data to ranked_players.csv with {len(final_df)} players and {len(available_cols)} columns")
    print(f"Columns included: {available_cols}")

if __name__ == "__main__":
    fpl_df = load_fpl_players()
    print(f"Loaded {len(fpl_df)} FPL players")
    
    # Check available CSV files and adjust as needed
    import os
    understat_file = None
    transfermarkt_file = None
    
    # Use the best available files
    understat_file = 'understat_combined_european.csv'  # Has the most comprehensive data
    transfermarkt_file = 'transfermarkt_combined_20250730_060120.csv'  # Latest combined data
    
    # Check if files exist
    import os
    if not os.path.exists(understat_file):
        understat_file = None
        for file in os.listdir('.'):
            if 'understat' in file.lower() and file.endswith('.csv'):
                understat_file = file
                break
    
    if not os.path.exists(transfermarkt_file):
        transfermarkt_file = None
        for file in os.listdir('.'):
            if 'transfermarkt' in file.lower() and file.endswith('.csv'):
                transfermarkt_file = file
                break
    
    if understat_file and transfermarkt_file:
        print(f"Using understat file: {understat_file}")
        print(f"Using transfermarkt file: {transfermarkt_file}")
        merge_external_stats(fpl_df, understat_file, transfermarkt_file)
    else:
        print("Missing required CSV files:")
        if not understat_file:
            print("- No understat CSV file found")
        if not transfermarkt_file:
            print("- No transfermarkt CSV file found")