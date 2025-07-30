#!/usr/bin/env python3
"""
Test script to demonstrate the Transfermarkt scraper functionality
"""

from services.transfermarkt_scraper import get_transfermarkt_profile
import json
import time

def test_transfermarkt_profiles():
    """Test Transfermarkt scraper with various Premier League players"""
    
    test_players = [
        'Mohamed Salah',
        'Cole Palmer', 
        'Bukayo Saka',
        'Erling Haaland',
        'Alexander Isak'
    ]
    
    print("🔍 Testing Transfermarkt Profile Scraper")
    print("=" * 50)
    
    results = {}
    
    for player in test_players:
        print(f"\n🔎 Fetching profile for: {player}")
        print("-" * 30)
        
        try:
            profile = get_transfermarkt_profile(player)
            
            if 'error' in profile:
                print(f"❌ Error: {profile['error']}")
                results[player] = {'status': 'error', 'data': profile}
            else:
                print(f"✅ Found: {profile['found_name']}")
                print(f"🏟️  Club: {profile['current_club']}")
                print(f"💰 Market Value: {profile['market_value']}")
                print(f"🔄 Transfers: {len(profile['transfer_history'])} found")
                print(f"🏥 Injuries: {profile['injury_history']['total_injuries']} ({profile['injury_history']['total_days_missed']} days)")
                print(f"🔗 Profile: {profile['profile_url']}")
                
                results[player] = {'status': 'success', 'data': profile}
            
        except Exception as e:
            print(f"💥 Exception: {e}")
            results[player] = {'status': 'exception', 'error': str(e)}
        
        # Be respectful with requests
        time.sleep(2)
    
    print("\n" + "=" * 50)
    print("📊 SUMMARY")
    print("=" * 50)
    
    successful = sum(1 for r in results.values() if r['status'] == 'success')
    failed = len(results) - successful
    
    print(f"✅ Successful: {successful}")
    print(f"❌ Failed: {failed}")
    print(f"📈 Success Rate: {(successful/len(results)*100):.1f}%")
    
    # Save detailed results
    with open('transfermarkt_test_results.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n💾 Detailed results saved to transfermarkt_test_results.json")
    
    return results

if __name__ == '__main__':
    test_transfermarkt_profiles()