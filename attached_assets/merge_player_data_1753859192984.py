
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

    understat_df['match_name'] = understat_df['player_name'].apply(lambda x: get_close_matches(x, fpl_df['name'], n=1, cutoff=0.8)[0] if get_close_matches(x, fpl_df['name'], n=1, cutoff=0.8) else None)
    transfermarkt_df['match_name'] = transfermarkt_df['name'].apply(lambda x: get_close_matches(x, fpl_df['name'], n=1, cutoff=0.8)[0] if get_close_matches(x, fpl_df['name'], n=1, cutoff=0.8) else None)

    merged = fpl_df.merge(understat_df, left_on='name', right_on='match_name', how='left')
    merged = merged.merge(transfermarkt_df, left_on='name', right_on='match_name', how='left', suffixes=('_understat', '_tm'))

    merged.to_csv('ranked_players.csv', index=False)
    print("Saved merged player data to ranked_players.csv")
