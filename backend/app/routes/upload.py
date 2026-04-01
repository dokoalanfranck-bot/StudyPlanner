import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, CourseSchedule, Course
from app.schemas import ScheduleResponse, CourseUpdate, CourseResponse, BulkDifficultyUpdate
from app.auth import get_current_user
from app.config import get_settings
from app.services.pdf_extractor import extract_courses_from_pdf

settings = get_settings()
router = APIRouter(prefix="/api/upload", tags=["upload"])

ALLOWED_TYPES = {"application/pdf"}


@router.post("/", response_model=ScheduleResponse, status_code=201)
def upload_pdf(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Validate file type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    # Read and validate size
    content = file.file.read()
    max_size = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"File too large (max {settings.max_upload_size_mb}MB)",
        )

    # Limit free users to 3 schedules
    if user.plan == "free":
        count = db.query(CourseSchedule).filter(CourseSchedule.user_id == user.id).count()
        if count >= 3:
            raise HTTPException(
                status_code=403,
                detail="Free plan limited to 3 schedules. Upgrade to premium.",
            )

    # Save file
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.pdf"
    file_path = upload_dir / stored_name
    file_path.write_bytes(content)

    try:
        # Extract courses
        extracted = extract_courses_from_pdf(str(file_path))
    except Exception:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="Could not parse PDF")

    # Save schedule
    schedule = CourseSchedule(
        user_id=user.id,
        original_filename=file.filename or "schedule.pdf",
        stored_filename=stored_name,
        extracted_data=extracted,
    )
    db.add(schedule)
    db.flush()

    # Save extracted courses
    for c in extracted:
        course = Course(
            schedule_id=schedule.id,
            name=c["name"],
            day_of_week=c["day_of_week"],
            start_time=c["start_time"],
            end_time=c["end_time"],
            room=c.get("room"),
            teacher=c.get("teacher"),
        )
        db.add(course)

    db.commit()
    db.refresh(schedule)
    return schedule


@router.get("/schedules", response_model=list[ScheduleResponse])
def list_schedules(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    schedules = (
        db.query(CourseSchedule)
        .filter(CourseSchedule.user_id == user.id)
        .order_by(CourseSchedule.created_at.desc())
        .all()
    )
    return schedules


@router.get("/schedules/{schedule_id}", response_model=ScheduleResponse)
def get_schedule(
    schedule_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    schedule = (
        db.query(CourseSchedule)
        .filter(CourseSchedule.id == schedule_id, CourseSchedule.user_id == user.id)
        .first()
    )
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return schedule


@router.put("/courses/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: uuid.UUID,
    data: CourseUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = (
        db.query(Course)
        .join(CourseSchedule)
        .filter(Course.id == course_id, CourseSchedule.user_id == user.id)
        .first()
    )
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(course, key, value)
    db.commit()
    db.refresh(course)
    return course


@router.put("/difficulties", response_model=list[CourseResponse])
def update_difficulties(
    data: BulkDifficultyUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = []
    for item in data.updates:
        course = (
            db.query(Course)
            .join(CourseSchedule)
            .filter(Course.id == item.course_id, CourseSchedule.user_id == user.id)
            .first()
        )
        if course:
            course.difficulty = item.difficulty
            updated.append(course)
    db.commit()
    for c in updated:
        db.refresh(c)
    return updated


@router.put("/schedules/{schedule_id}/validate", response_model=ScheduleResponse)
def validate_schedule(
    schedule_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    schedule = (
        db.query(CourseSchedule)
        .filter(CourseSchedule.id == schedule_id, CourseSchedule.user_id == user.id)
        .first()
    )
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    schedule.is_validated = True
    db.commit()
    db.refresh(schedule)
    return schedule
