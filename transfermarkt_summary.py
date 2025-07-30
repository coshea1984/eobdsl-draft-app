#!/usr/bin/env python3
"""
Summary analysis of Transfermarkt scraping results
"""

import json
import csv
import glob
from datetime import datetime

def analyze_transfermarkt_results():
    """Analyze all collected Transfermarkt data"""
    
    # Find all result files
    json_files = glob.glob('transfermarkt_*.json')
    
    all_results = []
    total_errors = []
    
    print("Transfermarkt Data Analysis")
    print("=" * 40)
    
    for json_file in json_files:
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
                
            batch_name = json_file.replace('transfermarkt_', '').replace('.json', '')
            results = data.get('results', [])
            errors = data.get('errors', [])
            metadata = data.get('metadata', {})
            
            print(f"\nBatch: {batch_name}")
            print(f"  Players processed: {len(results)}")
            print(f"  Errors: {len(errors)}")
            print(f"  Success rate: {metadata.get('success_rate', 0):.1f}%")
            
            all_results.extend(results)
            total_errors.extend(errors)
            
        except Exception as e:
            print(f"Error reading {json_file}: {e}")
    
    print(f"\n" + "=" * 40)
    print(f"COMBINED RESULTS")
    print(f"=" * 40)
    print(f"Total successful profiles: {len(all_results)}")
    print(f"Total errors: {len(total_errors)}")
    
    if all_results:
        # Injury analysis
        total_injuries = sum(r.get('injury_history', {}).get('total_injuries', 0) for r in all_results)
        total_days = sum(r.get('injury_history', {}).get('total_days_missed', 0) for r in all_results)
        
        print(f"\nInjury Statistics:")
        print(f"  Total injuries tracked: {total_injuries}")
        print(f"  Total days missed: {total_days}")
        print(f"  Average injuries per player: {total_injuries/len(all_results):.1f}")
        print(f"  Average days missed per player: {total_days/len(all_results):.1f}")
        
        # Top injury-prone players
        injury_sorted = sorted(all_results, 
                             key=lambda x: x.get('injury_history', {}).get('total_days_missed', 0), 
                             reverse=True)
        
        print(f"\nMost Injury-Prone Players (Days Missed):")
        for i, player in enumerate(injury_sorted[:10], 1):
            name = player.get('found_name', 'Unknown')
            days = player.get('injury_history', {}).get('total_days_missed', 0)
            injuries = player.get('injury_history', {}).get('total_injuries', 0)
            print(f"  {i:2d}. {name:<20} - {days:3d} days ({injuries:2d} injuries)")
        
        # Create combined CSV
        combined_csv = f'transfermarkt_combined_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        with open(combined_csv, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['found_name', 'current_club', 'market_value', 
                         'total_injuries', 'total_days_missed', 'transfer_count', 'profile_url']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for result in all_results:
                writer.writerow({
                    'found_name': result.get('found_name', ''),
                    'current_club': result.get('current_club', ''),
                    'market_value': result.get('market_value', ''),
                    'total_injuries': result.get('injury_history', {}).get('total_injuries', 0),
                    'total_days_missed': result.get('injury_history', {}).get('total_days_missed', 0),
                    'transfer_count': len(result.get('transfer_history', [])),
                    'profile_url': result.get('profile_url', '')
                })
        
        print(f"\nCombined data saved to: {combined_csv}")
    
    return len(all_results), len(total_errors)

if __name__ == '__main__':
    analyze_transfermarkt_results()