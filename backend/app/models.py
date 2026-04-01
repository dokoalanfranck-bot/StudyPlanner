import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON, Enum,
    TypeDecorator, CHAR,
)
from sqlalchemy.orm import relationship
from app.database import Base
import enum


# Portable UUID type that works with both PostgreSQL and SQLite
class UUID(TypeDecorator):
    """Platform-independent UUID type. Stores as CHAR(32) on SQLite."""
    impl = CHAR(32)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            if isinstance(value, uuid.UUID):
                return value.hex
            return uuid.UUID(value).hex
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(value)
        return value


class PlanTier(str, enum.Enum):
    FREE = "free"
    PREMIUM = "premium"


class DifficultyLevel(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    VERY_HARD = "very_hard"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=True)  # null for OAuth users
    full_name = Column(String(255), nullable=False)
    language = Column(String(5), default="fr")
    plan = Column(Enum(PlanTier), default=PlanTier.FREE)
    is_admin = Column(Boolean, default=False)
    oauth_provider = Column(String(50), nullable=True)
    oauth_id = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    schedules = relationship("CourseSchedule", back_populates="user", cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    study_plans = relationship("StudyPlan", back_populates="user", cascade="all, delete-orphan")


class CourseSchedule(Base):
    __tablename__ = "course_schedules"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    extracted_data = Column(JSON, nullable=True)
    is_validated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="schedules")
    courses = relationship("Course", back_populates="schedule", cascade="all, delete-orphan")


class Course(Base):
    __tablename__ = "courses"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    schedule_id = Column(UUID(), ForeignKey("course_schedules.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    day_of_week = Column(Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time = Column(String(5), nullable=False)  # "08:00"
    end_time = Column(String(5), nullable=False)    # "10:00"
    room = Column(String(100), nullable=True)
    teacher = Column(String(255), nullable=True)
    difficulty = Column(Enum(DifficultyLevel), default=DifficultyLevel.MEDIUM)

    schedule = relationship("CourseSchedule", back_populates="courses")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    study_start_time = Column(String(5), default="08:00")
    study_end_time = Column(String(5), default="22:00")
    min_break_minutes = Column(Integer, default=15)
    max_study_block_minutes = Column(Integer, default=90)
    free_weekend = Column(Boolean, default=False)
    free_saturday = Column(Boolean, default=False)
    free_sunday = Column(Boolean, default=True)
    preferred_study_times = Column(JSON, default=list)  # ["morning", "afternoon", "evening"]
    available_slots = Column(JSON, default=dict)  # {"0": ["08:00-09:30"], ...}
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="preferences")


class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    schedule_id = Column(UUID(), ForeignKey("course_schedules.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), default="Mon planning d'étude")
    variant = Column(Integer, default=1)
    plan_data = Column(JSON, nullable=False)  # Full generated plan
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="study_plans")
    schedule = relationship("CourseSchedule")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    schedule_id = Column(UUID(), ForeignKey("course_schedules.id", ondelete="SET NULL"), nullable=True)
    user_message = Column(Text, nullable=False)
    bot_response = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User")
    schedule = relationship("CourseSchedule")
