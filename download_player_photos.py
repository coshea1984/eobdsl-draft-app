
#!/usr/bin/env python3
"""
Download player photos for enhanced profiles
Uses free sources: Wikimedia, official team sites, etc.
"""

import requests
import os
from urllib.parse import quote
import json
import time

def download_player_photo(player_name, team_name):
    """Download player photo from Wikimedia Commons"""
    try:
        # Create photos directory
        os.makedirs('static/player_photos', exist_ok=True)
        
        # Search Wikimedia Commons API
        search_url = f"https://commons.wikimedia.org/w/api.php"
        params = {
            'action': 'query',
            'format': 'json',
            'list': 'search',
            'srsearch': f'"{player_name}" footballer {team_name}',
            'srnamespace': 6,  # File namespace
            'srlimit': 5
        }
        
        response = requests.get(search_url, params=params)
        data = response.json()
        
        if 'query' in data and 'search' in data['query'] and data['query']['search']:
            # Get first result
            file_title = data['query']['search'][0]['title']
            
            # Get file info
            info_params = {
                'action': 'query',
                'format': 'json',
                'titles': file_title,
                'prop': 'imageinfo',
                'iiprop': 'url'
            }
            
            info_response = requests.get(search_url, params=info_params)
            info_data = info_response.json()
            
            pages = info_data['query']['pages']
            for page_id in pages:
                if 'imageinfo' in pages[page_id]:
                    image_url = pages[page_id]['imageinfo'][0]['url']
                    
                    # Download image
                    img_response = requests.get(image_url)
                    if img_response.status_code == 200:
                        filename = f"static/player_photos/{player_name.replace(' ', '_')}.jpg"
                        with open(filename, 'wb') as f:
                            f.write(img_response.content)
                        print(f"Downloaded photo for {player_name}")
                        return filename
                        
        time.sleep(0.5)  # Rate limiting
        return None
        
    except Exception as e:
        print(f"Error downloading photo for {player_name}: {e}")
        return None

# List of top players to download photos for
TOP_PLAYERS = [
    ("Mohamed Salah", "Liverpool"),
    ("Erling Haaland", "Man City"), 
    ("Cole Palmer", "Chelsea"),
    ("Bruno Borges Fernandes", "Man Utd"),
    ("Bukayo Saka", "Arsenal"),
    ("Son Heung-min", "Spurs"),
    ("Kevin De Bruyne", "Man City"),
    ("Virgil van Dijk", "Liverpool"),
    ("Harry Kane", "England"),
    ("Phil Foden", "Man City"),
    ("Alexander Isak", "Newcastle"),
    ("Martin Ødegaard", "Arsenal"),
    ("Darwin Núñez", "Liverpool"),
    ("Marcus Rashford", "Man Utd"),
    ("Ollie Watkins", "Aston Villa"),
    ("Jarrod Bowen", "West Ham"),
    ("Dominic Solanke", "Bournemouth"),
    ("Ivan Toney", "Brentford"),
    ("Luis Díaz", "Liverpool"),
    ("Anthony Gordon", "Newcastle")
]

if __name__ == '__main__':
    print("Starting player photo downloads...")
    for player, team in TOP_PLAYERS:
        download_player_photo(player, team)
        time.sleep(1)  # Rate limiting
    print("Photo download complete!")
