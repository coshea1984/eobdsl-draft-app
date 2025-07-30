#!/usr/bin/env python3
"""
Understat data integration service for combining European league data
with EPL draft analysis and player comparison
"""

import pandas as pd
import os
import logging
from typing import Dict, List, Optional
import json
from datetime import datetime

logging.basicConfig(level=logging.INFO)

class UnderstatIntegration:
    """Service for integrating Understat data into draft analysis"""
    
    def __init__(self):
        self.european_data = None
        self.league_coefficients = {
            'bundesliga': 0.95,    # Bundesliga strength coefficient
            'serie_a': 0.92,       # Serie A strength coefficient  
            'la_liga': 0.98,       # La Liga strength coefficient
            'ligue_1': 0.88,       # Ligue 1 strength coefficient
            'epl': 1.00            # Premier League baseline
        }
        
    def load_european_data(self, combined_file="understat_combined_european.csv"):
        """Load combined European league data"""
        try:
            if os.path.exists(combined_file):
                self.european_data = pd.read_csv(combined_file)
                logging.info(f"Loaded {len(self.european_data)} European players from {combined_file}")
                return True
            else:
                logging.warning(f"European data file not found: {combined_file}")
                return False
        except Exception as e:
            logging.error(f"Error loading European data: {e}")
            return False
    
    def calculate_epl_equivalent_stats(self, player_data, league):
        """
        Calculate EPL-equivalent statistics using league coefficients
        
        Args:
            player_data (dict): Player statistics
            league (str): League name
            
        Returns:
            dict: EPL-adjusted statistics
        """
        coefficient = self.league_coefficients.get(league.lower(), 1.0)
        
        adjusted_stats = player_data.copy()
        
        # Adjust key metrics
        adjusted_stats['epl_equivalent_xG'] = player_data['xG'] * coefficient
        adjusted_stats['epl_equivalent_xA'] = player_data['xA'] * coefficient
        adjusted_stats['epl_equivalent_goals'] = player_data['goals'] * coefficient
        adjusted_stats['epl_equivalent_assists'] = player_data['assists'] * coefficient
        adjusted_stats['league_coefficient'] = coefficient
        
        return adjusted_stats
    
    def find_comparable_players(self, target_stats, position=None, top_n=10):
        """
        Find European players with similar EPL-equivalent statistics
        
        Args:
            target_stats (dict): Target player statistics to match
            position (str): Player position filter
            top_n (int): Number of similar players to return
            
        Returns:
            list: Similar players with EPL-equivalent stats
        """
        if self.european_data is None:
            logging.warning("No European data loaded")
            return []
        
        try:
            df = self.european_data.copy()
            
            # Filter by position if specified
            if position:
                df = df[df['position'].str.contains(position, case=False, na=False)]
            
            # Calculate EPL-equivalent stats for all players
            df['epl_equivalent_xG'] = df.apply(
                lambda row: row['xG'] * self.league_coefficients.get(row['league'].lower(), 1.0), 
                axis=1
            )
            df['epl_equivalent_goals'] = df.apply(
                lambda row: row['goals'] * self.league_coefficients.get(row['league'].lower(), 1.0), 
                axis=1
            )
            
            # Calculate similarity score based on xG and goals
            target_xg = target_stats.get('xG', 0)
            target_goals = target_stats.get('goals', 0)
            
            df['similarity_score'] = (
                abs(df['epl_equivalent_xG'] - target_xg) +
                abs(df['epl_equivalent_goals'] - target_goals)
            )
            
            # Sort by similarity and return top matches
            similar_players = df.nsmallest(top_n, 'similarity_score')
            
            return similar_players.to_dict('records')
            
        except Exception as e:
            logging.error(f"Error finding comparable players: {e}")
            return []
    
    def get_league_top_performers(self, league, metric='xG', top_n=20):
        """Get top performers from a specific league"""
        if self.european_data is None:
            return []
        
        try:
            league_data = self.european_data[
                self.european_data['league'].str.lower() == league.lower()
            ]
            
            if league_data.empty:
                return []
            
            # Sort by specified metric
            top_performers = league_data.nlargest(top_n, metric)
            
            # Add EPL-equivalent stats
            result = []
            for _, player in top_performers.iterrows():
                player_dict = player.to_dict()
                epl_adjusted = self.calculate_epl_equivalent_stats(player_dict, league)
                result.append(epl_adjusted)
            
            return result
            
        except Exception as e:
            logging.error(f"Error getting top performers: {e}")
            return []
    
    def generate_draft_insights(self, player_name, player_stats):
        """
        Generate draft insights by comparing to European players
        
        Args:
            player_name (str): EPL player name
            player_stats (dict): EPL player statistics
            
        Returns:
            dict: Draft insights and comparisons
        """
        if self.european_data is None:
            return {'error': 'No European data available'}
        
        try:
            # Find similar players
            similar_players = self.find_comparable_players(player_stats, top_n=5)
            
            # Calculate overall European ranking equivalent
            all_players = self.european_data.copy()
            all_players['epl_equivalent_xG'] = all_players.apply(
                lambda row: row['xG'] * self.league_coefficients.get(row['league'].lower(), 1.0), 
                axis=1
            )
            
            player_epl_xg = player_stats.get('xG', 0)
            better_players = len(all_players[all_players['epl_equivalent_xG'] > player_epl_xg])
            total_players = len(all_players)
            percentile = ((total_players - better_players) / total_players) * 100
            
            return {
                'player_name': player_name,
                'epl_stats': player_stats,
                'european_percentile': round(percentile, 1),
                'similar_european_players': similar_players[:3],
                'draft_recommendation': self._generate_recommendation(percentile, similar_players)
            }
            
        except Exception as e:
            logging.error(f"Error generating draft insights: {e}")
            return {'error': str(e)}
    
    def _generate_recommendation(self, percentile, similar_players):
        """Generate draft recommendation based on European comparison"""
        if percentile >= 90:
            risk = "Very Low"
            recommendation = "Premium pick - exceptional European-level performance"
        elif percentile >= 75:
            risk = "Low"
            recommendation = "Strong pick - above-average European comparison"
        elif percentile >= 50:
            risk = "Medium"
            recommendation = "Solid pick - average European performance level"
        elif percentile >= 25:
            risk = "High"
            recommendation = "Risky pick - below-average European comparison"
        else:
            risk = "Very High"
            recommendation = "Avoid - poor European performance equivalent"
        
        return {
            'risk_level': risk,
            'recommendation': recommendation,
            'percentile': percentile
        }
    
    def export_combined_analysis(self, output_file="combined_european_epl_analysis.csv"):
        """Export combined analysis with EPL equivalents"""
        if self.european_data is None:
            return False
        
        try:
            df = self.european_data.copy()
            
            # Calculate EPL equivalents for all players
            for league in self.league_coefficients.keys():
                if league == 'epl':
                    continue
                    
                mask = df['league'].str.lower() == league
                coefficient = self.league_coefficients[league]
                
                df.loc[mask, 'epl_equivalent_xG'] = df.loc[mask, 'xG'] * coefficient
                df.loc[mask, 'epl_equivalent_xA'] = df.loc[mask, 'xA'] * coefficient
                df.loc[mask, 'epl_equivalent_goals'] = df.loc[mask, 'goals'] * coefficient
                df.loc[mask, 'epl_equivalent_assists'] = df.loc[mask, 'assists'] * coefficient
                df.loc[mask, 'league_coefficient'] = coefficient
            
            # Sort by EPL-equivalent xG
            df = df.sort_values('epl_equivalent_xG', ascending=False, na_last=True)
            
            # Save to CSV
            df.to_csv(output_file, index=False)
            logging.info(f"Combined analysis exported to {output_file}")
            
            return True
            
        except Exception as e:
            logging.error(f"Error exporting combined analysis: {e}")
            return False

def main():
    """Test the integration service"""
    integration = UnderstatIntegration()
    
    # Load European data
    if integration.load_european_data():
        print("European data loaded successfully")
        
        # Test finding similar players
        test_stats = {'xG': 20.0, 'goals': 18, 'xA': 8.5, 'assists': 12}
        similar = integration.find_comparable_players(test_stats, top_n=5)
        
        print(f"\nPlayers similar to test stats (xG: 20.0, goals: 18):")
        for player in similar[:3]:
            print(f"  {player['player_name']} ({player['league']}): {player['xG']:.1f} xG, {player['goals']} goals")
        
        # Test draft insights
        insights = integration.generate_draft_insights("Test Player", test_stats)
        print(f"\nDraft insights:")
        print(f"  European percentile: {insights.get('european_percentile')}%")
        print(f"  Recommendation: {insights.get('draft_recommendation', {}).get('recommendation')}")
        
        # Export combined analysis
        integration.export_combined_analysis()
        
    else:
        print("Failed to load European data")

if __name__ == '__main__':
    main()