from app import db
from datetime import datetime, timezone
from sqlalchemy import func
import json

class DraftRoom(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    creator_name = db.Column(db.String(50), nullable=False)
    max_participants = db.Column(db.Integer, default=10)
    current_participants = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default='waiting')  # waiting, active, completed
    current_pick = db.Column(db.Integer, default=1)
    current_round = db.Column(db.Integer, default=1)
    snake_direction = db.Column(db.String(10), default='forward')  # forward, reverse
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    draft_order = db.Column(db.Text)  # JSON string of draft order
    is_live_eobdsl = db.Column(db.Boolean, default=False)  # Special EOBDSL live draft
    
    # Relationships
    participants = db.relationship('DraftParticipant', backref='room', lazy=True, cascade='all, delete-orphan')
    picks = db.relationship('DraftPick', backref='room', lazy=True, cascade='all, delete-orphan')

class EOBDSLTeam(db.Model):
    """Official EOBDSL teams with authentication keywords"""
    id = db.Column(db.Integer, primary_key=True)
    team_name = db.Column(db.String(100), nullable=False, unique=True)
    login_keyword = db.Column(db.String(50), nullable=False, unique=True)
    manager_name = db.Column(db.String(100))  # Optional real manager name
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    def __repr__(self):
        return f'<EOBDSLTeam {self.team_name}>'

class DraftParticipant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('draft_room.id'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    is_bot = db.Column(db.Boolean, default=False)
    bot_personality = db.Column(db.String(20))  # aggressive, conservative, balanced, position_focused
    draft_position = db.Column(db.Integer)
    team_name = db.Column(db.String(50))
    budget_remaining = db.Column(db.Float, default=100.0)
    is_current_turn = db.Column(db.Boolean, default=False)
    
    # Relationships
    picks = db.relationship('DraftPick', backref='participant', lazy=True)

class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(10))  # GK, DEF, MID, FWD
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'))
    fpl_price = db.Column(db.Float)  # Current FPL price
    total_points = db.Column(db.Integer, default=0)
    potential_defensive_points = db.Column(db.Integer, default=0)  # Points from new defensive rules
    goals_scored = db.Column(db.Integer, default=0)
    assists = db.Column(db.Integer, default=0)
    clean_sheets = db.Column(db.Integer, default=0)
    minutes = db.Column(db.Integer, default=0)
    form = db.Column(db.Float, default=0.0)  # FPL form rating
    selected_by_percent = db.Column(db.Float, default=0.0)
    market_value = db.Column(db.Float)
    adjusted_rating = db.Column(db.Integer, default=50)
    league = db.Column(db.String(50), default='Premier League')
    season = db.Column(db.String(10), default='2024-25')  # Season identifier
    injury_status = db.Column(db.String(20), default='Available')  # Available, Injured, Suspended, Doubtful
    points_per_game = db.Column(db.Float, default=0.0)  # Calculated points per game
    nationality = db.Column(db.String(50))  # Player nationality
    age = db.Column(db.Integer)  # Player age
    expected_goals = db.Column(db.Float)  # xG from advanced stats
    expected_assists = db.Column(db.Float)  # xA from advanced stats
    yellow_cards = db.Column(db.Integer, default=0)
    red_cards = db.Column(db.Integer, default=0)
    bonus = db.Column(db.Integer, default=0)
    starts = db.Column(db.Integer, default=0)
    team_name = db.Column(db.String(100))  # Team name for display
    ict_index = db.Column(db.Float)  # ICT Index from FPL
    influence = db.Column(db.Float)  # Influence score
    creativity = db.Column(db.Float)  # Creativity score
    threat = db.Column(db.Float)  # Threat score
    
    # Relationships
    team = db.relationship('Team', backref='players')

class DraftPick(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('draft_room.id'), nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey('draft_participant.id'), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id'), nullable=False)
    pick_number = db.Column(db.Integer, nullable=False)
    round_number = db.Column(db.Integer, nullable=False)
    pick_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    player = db.relationship('Player', backref='draft_picks')

class LeagueCoefficient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    league_name = db.Column(db.String(50), unique=True, nullable=False)
    coefficient = db.Column(db.Float, nullable=False)
    uefa_ranking = db.Column(db.Integer)
    description = db.Column(db.Text)

class Team(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    short_name = db.Column(db.String(10))
    strength = db.Column(db.Integer, default=3)

class ManagerReputation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    manager_name = db.Column(db.String(50), unique=True, nullable=False)
    reputation_points = db.Column(db.Integer, default=1000)
    drafts_completed = db.Column(db.Integer, default=0)
    avg_finish_position = db.Column(db.Float, default=0.0)
    best_finish = db.Column(db.Integer)
    total_points_scored = db.Column(db.Integer, default=0)
    favorite_formation = db.Column(db.String(10))
    last_active = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
