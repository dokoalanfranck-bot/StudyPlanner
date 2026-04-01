import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# --- Auth ---
class UserCreate(BaseModel):
    email: str = Field(pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    language: str = Field(default="fr", pattern="^(fr|en)$")


class UserLogin(BaseModel):
    email: str = Field(pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    password: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    language: str
    plan: str
    is_admin: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


# --- Courses ---
class CourseBase(BaseModel):
    name: str = Field(max_length=255)
    day_of_week: int = Field(ge=0, le=6)
    start_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    room: Optional[str] = None
    teacher: Optional[str] = None
    difficulty: str = "medium"


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=255)
    day_of_week: Optional[int] = Field(default=None, ge=0, le=6)
    start_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    end_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    room: Optional[str] = None
    teacher: Optional[str] = None
    difficulty: Optional[str] = None


class CourseResponse(CourseBase):
    id: uuid.UUID
    schedule_id: uuid.UUID

    class Config:
        from_attributes = True


# --- Schedule ---
class ScheduleResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    is_validated: bool
    created_at: datetime
    courses: list[CourseResponse] = []

    class Config:
        from_attributes = True


# --- Preferences ---
class PreferenceUpdate(BaseModel):
    study_start_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    study_end_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    min_break_minutes: Optional[int] = Field(default=None, ge=5, le=60)
    max_study_block_minutes: Optional[int] = Field(default=None, ge=15, le=180)
    free_weekend: Optional[bool] = None
    free_saturday: Optional[bool] = None
    free_sunday: Optional[bool] = None
    preferred_study_times: Optional[list[str]] = None
    available_slots: Optional[dict] = None  # {"0": ["08:00-08:30", ...], ...}


class PreferenceResponse(BaseModel):
    id: uuid.UUID
    study_start_time: str
    study_end_time: str
    min_break_minutes: int
    max_study_block_minutes: int
    free_weekend: bool
    free_saturday: bool
    free_sunday: bool
    preferred_study_times: list[str]
    available_slots: dict

    class Config:
        from_attributes = True


# --- Study Plan ---
class GenerateRequest(BaseModel):
    schedule_id: uuid.UUID
    variant: int = Field(default=1, ge=1, le=5)


class StudySlot(BaseModel):
    subject: str
    day_of_week: int
    start_time: str
    end_time: str
    slot_type: str  # "study", "review", "break"
    difficulty: str


class StudyPlanResponse(BaseModel):
    id: uuid.UUID
    name: str
    variant: int
    plan_data: list[StudySlot]
    created_at: datetime

    class Config:
        from_attributes = True


# --- Difficulty update ---
class DifficultyUpdate(BaseModel):
    course_id: uuid.UUID
    difficulty: str = Field(pattern="^(easy|medium|hard|very_hard)$")


class BulkDifficultyUpdate(BaseModel):
    updates: list[DifficultyUpdate]
