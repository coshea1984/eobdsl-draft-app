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
    
    # Relationships
    participants = db.relationship('DraftParticipant', backref='room', lazy=True, cascade='all, delete-orphan')
    picks = db.relationship('DraftPick', backref='room', lazy=True, cascade='all, delete-orphan')

class DraftParticipant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('draft_room.id'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    is_bot = db.Column(db.Boolean, default=False)
    bot_personality = db.Column(db.String(20))  # aggressive, conservative, balanced, position_focused
    draft_position = db.Column(db.Integer)
    team_name = db.Column(db.String(50))
    budget_remaining = db.Column(db.Float, default=100.0)
    
    # Relationships
    picks = db.relationship('DraftPick', backref='participant', lazy=True)

class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    api_id = db.Column(db.String(20), unique=True)
    fpl_id = db.Column(db.Integer, unique=True)  # Fantasy Premier League ID
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(10))  # GK, DEF, MID, FWD
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'))
    league = db.Column(db.String(50), default='Premier League')
    nationality = db.Column(db.String(50))
    age = db.Column(db.Integer)
    market_value = db.Column(db.Float)
    fpl_price = db.Column(db.Float)  # Current FPL price
    
    # Performance stats
    goals_scored = db.Column(db.Integer, default=0)
    assists = db.Column(db.Integer, default=0)
    appearances = db.Column(db.Integer, default=0)
    minutes_played = db.Column(db.Integer, default=0)
    yellow_cards = db.Column(db.Integer, default=0)
    red_cards = db.Column(db.Integer, default=0)
    
    # FPL specific stats
    total_points = db.Column(db.Integer, default=0)
    points_per_game = db.Column(db.Float, default=0.0)
    selected_by_percent = db.Column(db.Float, default=0.0)
    form = db.Column(db.Float, default=0.0)  # FPL form rating
    bonus_points = db.Column(db.Integer, default=0)
    bps = db.Column(db.Integer, default=0)  # Bonus Points System score
    ict_index = db.Column(db.Float, default=0.0)  # Influence, Creativity, Threat
    
    # Goalkeeper specific
    saves = db.Column(db.Integer, default=0)
    clean_sheets = db.Column(db.Integer, default=0)
    goals_conceded = db.Column(db.Integer, default=0)
    
    # Expected stats
    expected_goals = db.Column(db.Float, default=0.0)
    expected_assists = db.Column(db.Float, default=0.0)
    expected_goals_conceded = db.Column(db.Float, default=0.0)
    
    # New 2025-26 defensive contribution stats
    potential_defensive_points = db.Column(db.Integer, default=0)  # Points from new defensive rules
    clearances = db.Column(db.Integer, default=0)
    blocks = db.Column(db.Integer, default=0)
    interceptions = db.Column(db.Integer, default=0)
    tackles = db.Column(db.Integer, default=0)
    recoveries = db.Column(db.Integer, default=0)  # For mids/forwards
    
    # Draft and fantasy context
    injury_status = db.Column(db.String(20), default='Available')
    fixture_difficulty = db.Column(db.Float, default=3.0)
    league_coefficient = db.Column(db.Float, default=1.0)
    adjusted_rating = db.Column(db.Float, default=0.0)
    
    last_updated = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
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
    league = db.Column(db.String(50), default='Premier League')
    
    # FPL team strength ratings
    strength_overall = db.Column(db.Float, default=3.0)
    strength_attack = db.Column(db.Float, default=3.0)
    strength_defence = db.Column(db.Float, default=3.0)
    
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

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
