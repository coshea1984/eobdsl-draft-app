#!/usr/bin/env python3
"""
Setup script to initialize EOBDSL teams with authentication keywords
"""

from app import app, db
from models import EOBDSLTeam

def setup_eobdsl_teams():
    """Initialize the 8 EOBDSL teams with easy-to-remember keywords"""
    
    with app.app_context():
        # Create tables if they don't exist
        db.create_all()
        
        # Clear existing teams
        EOBDSLTeam.query.delete()
        
        # Define the 8 EOBDSL teams with easy keywords
        teams = [
            {'team_name': 'LA Squirrels', 'login_keyword': 'squirrels'},
            {'team_name': 'Venk', 'login_keyword': 'venk'},
            {'team_name': 'Wizards', 'login_keyword': 'wizards'},
            {'team_name': 'CTU', 'login_keyword': 'ctu'},
            {'team_name': 'Hodspurs', 'login_keyword': 'hodspurs'},
            {'team_name': 'Right Touch', 'login_keyword': 'righttouch'},
            {'team_name': 'Spice Boys', 'login_keyword': 'spiceboys'},
            {'team_name': 'Olympic Torch', 'login_keyword': 'torch'}
        ]
        
        # Add teams to database
        for team_data in teams:
            team = EOBDSLTeam(
                team_name=team_data['team_name'],
                login_keyword=team_data['login_keyword']
            )
            db.session.add(team)
        
        db.session.commit()
        
        print("✅ Successfully created 8 EOBDSL teams:")
        for team_data in teams:
            print(f"   • {team_data['team_name']} → keyword: '{team_data['login_keyword']}'")
        
        print("\n🏆 Teams can now access the Live EOBDSL Draft!")

if __name__ == '__main__':
    setup_eobdsl_teams()