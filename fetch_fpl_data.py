import requests
import json

def fetch_fpl_data(save_path='fpl_data.json'):
    url = "https://fantasy.premierleague.com/api/bootstrap-static/"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        with open(save_path, "w") as f:
            json.dump(response.json(), f, indent=2)
        print(f"Saved FPL data to {save_path}")
    else:
        print(f"Failed to fetch FPL data. Status code: {response.status_code}")

if __name__ == "__main__":
    fetch_fpl_data()