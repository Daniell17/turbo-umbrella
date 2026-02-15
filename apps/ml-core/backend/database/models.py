"""
Database models for the Football Tactical Analysis Platform
"""
from sqlalchemy import Column, String, Integer, DateTime, Text, Boolean, ForeignKey, JSON, DECIMAL, UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from datetime import datetime
import uuid

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    avatar_url = Column(Text)
    team_affiliation = Column(String(255))
    role = Column(String(50), default='user')
    is_active = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    preferences = relationship("UserPreferences", back_populates="user", uselist=False)
    settings = relationship("UserSettings", back_populates="user", uselist=False)
    teams = relationship("Team", back_populates="created_by_user")
    notifications = relationship("Notification", back_populates="user")
    analyses = relationship("Analysis", back_populates="user")

class UserPreferences(Base):
    __tablename__ = 'user_preferences'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    theme = Column(String(20), default='dark')
    language = Column(String(10), default='en')
    notifications = Column(JSON)
    accessibility_settings = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="preferences")

class UserSettings(Base):
    __tablename__ = 'user_settings'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    privacy_settings = Column(JSON)
    data_sharing_settings = Column(JSON)
    api_settings = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="settings")

class Team(Base):
    __tablename__ = 'teams'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    logo_url = Column(Text)
    founded_year = Column(Integer)
    league = Column(String(100))
    country = Column(String(100))
    coach_name = Column(String(255))
    formation_preference = Column(String(50))
    tactical_style = Column(String(100))
    created_by = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    created_by_user = relationship("User", back_populates="teams")
    players = relationship("Player", back_populates="team")
    analyses = relationship("Analysis", back_populates="team")

class Player(Base):
    __tablename__ = 'players'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    team_id = Column(PostgresUUID(as_uuid=True), ForeignKey('teams.id'), nullable=False)
    name = Column(String(255), nullable=False)
    position = Column(String(50))
    jersey_number = Column(Integer)
    age = Column(Integer)
    height = Column(Integer)  # in cm
    weight = Column(Integer)  # in kg
    nationality = Column(String(100))
    photo_url = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    team = relationship("Team", back_populates="players")

class Analysis(Base):
    __tablename__ = 'analyses'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    team_id = Column(PostgresUUID(as_uuid=True), ForeignKey('teams.id'))
    title = Column(String(255), nullable=False)
    description = Column(Text)
    video_file_path = Column(Text)
    status = Column(String(20), default='pending')  # pending, processing, completed, failed
    progress = Column(Integer, default=0)  # 0-100
    results = Column(JSON)
    analysis_metadata = Column(JSON)
    is_public = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", back_populates="analyses")
    team = relationship("Team", back_populates="analyses")
    collaborators = relationship("AnalysisCollaborator", back_populates="analysis")
    comments = relationship("AnalysisComment", back_populates="analysis")
    insights = relationship("TacticalInsight", back_populates="analysis")
    predictions = relationship("Prediction", back_populates="analysis")

class AnalysisCollaborator(Base):
    __tablename__ = 'analysis_collaborators'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id = Column(PostgresUUID(as_uuid=True), ForeignKey('analyses.id'), nullable=False)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    role = Column(String(50), default='viewer')  # viewer, editor, admin
    invited_by = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'))
    invited_at = Column(DateTime, default=datetime.utcnow)
    accepted_at = Column(DateTime)
    status = Column(String(20), default='pending')  # pending, accepted, declined
    
    # Relationships
    analysis = relationship("Analysis", back_populates="collaborators")
    user = relationship("User", foreign_keys=[user_id])
    inviter = relationship("User", foreign_keys=[invited_by])

class AnalysisComment(Base):
    __tablename__ = 'analysis_comments'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id = Column(PostgresUUID(as_uuid=True), ForeignKey('analyses.id'), nullable=False)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    content = Column(Text, nullable=False)
    parent_comment_id = Column(PostgresUUID(as_uuid=True), ForeignKey('analysis_comments.id'))
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    analysis = relationship("Analysis", back_populates="comments")
    user = relationship("User")
    parent_comment = relationship("AnalysisComment", remote_side=[id])

class Benchmark(Base):
    __tablename__ = 'benchmarks'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_name = Column(String(100), nullable=False)
    category = Column(String(50))  # team, player, tactical
    value = Column(DECIMAL(10, 2))
    unit = Column(String(20))
    percentile = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

class Leaderboard(Base):
    __tablename__ = 'leaderboards'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String(50))  # team_performance, player_stats, analyst_accuracy
    period = Column(String(20))  # daily, weekly, monthly, season
    rankings = Column(JSON)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Prediction(Base):
    __tablename__ = 'predictions'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id = Column(PostgresUUID(as_uuid=True), ForeignKey('analyses.id'), nullable=False)
    prediction_type = Column(String(50))  # match_outcome, player_performance, tactical_effectiveness
    predicted_value = Column(JSON)
    confidence_score = Column(DECIMAL(3, 2))
    actual_value = Column(JSON)
    accuracy_score = Column(DECIMAL(3, 2))
    created_at = Column(DateTime, default=datetime.utcnow)
    verified_at = Column(DateTime)
    
    # Relationships
    analysis = relationship("Analysis", back_populates="predictions")

class TacticalInsight(Base):
    __tablename__ = 'tactical_insights'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id = Column(PostgresUUID(as_uuid=True), ForeignKey('analyses.id'), nullable=False)
    insight_type = Column(String(50))  # formation, pressing, transition, set_piece
    title = Column(String(255))
    description = Column(Text)
    confidence_level = Column(String(20))  # low, medium, high
    supporting_data = Column(JSON)
    recommendations = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    analysis = relationship("Analysis", back_populates="insights")

class DataExport(Base):
    __tablename__ = 'data_exports'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    export_type = Column(String(50))  # analysis, team_data, player_stats
    format = Column(String(20))  # json, csv, excel, pdf
    status = Column(String(20), default='pending')  # pending, processing, completed, failed
    file_url = Column(Text)
    parameters = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Relationships
    user = relationship("User")

class Notification(Base):
    __tablename__ = 'notifications'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    type = Column(String(50))  # analysis_complete, collaboration_invite, system_alert
    title = Column(String(255))
    message = Column(Text)
    data = Column(JSON)
    read_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="notifications")

class FilterPreset(Base):
    __tablename__ = 'filter_presets'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    name = Column(String(255), nullable=False)
    filter_type = Column(String(50))  # analysis, team, player
    filters = Column(JSON)
    is_public = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User")

class LiveAnalysis(Base):
    __tablename__ = 'live_analyses'
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    match_id = Column(String(255), nullable=False)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    status = Column(String(20), default='active')  # active, paused, stopped
    stream_url = Column(Text)
    analysis_config = Column(JSON)
    real_time_data = Column(JSON)
    started_at = Column(DateTime, default=datetime.utcnow)
    stopped_at = Column(DateTime)
    
    # Relationships
    user = relationship("User")
