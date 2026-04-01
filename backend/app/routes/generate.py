import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, CourseSchedule, Course, StudyPlan, UserPreference
from app.schemas import GenerateRequest, StudyPlanResponse
from app.auth import get_current_user
from app.services.scheduler import generate_study_plan

router = APIRouter(prefix="/api/generate", tags=["generate"])


@router.post("/", response_model=StudyPlanResponse, status_code=201)
def generate(
    data: GenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Verify schedule belongs to user
    schedule = (
        db.query(CourseSchedule)
        .filter(CourseSchedule.id == data.schedule_id, CourseSchedule.user_id == user.id)
        .first()
    )
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    # Free users limited to 1 variant
    if user.plan == "free" and data.variant > 1:
        raise HTTPException(
            status_code=403,
            detail="Free plan limited to 1 variant. Upgrade to premium.",
        )

    # Get courses
    courses = db.query(Course).filter(Course.schedule_id == schedule.id).all()
    if not courses:
        raise HTTPException(status_code=400, detail="Aucun cours trouvé dans cet emploi du temps. Veuillez re-importer votre PDF.")

    courses_data = [
        {
            "name": c.name,
            "day_of_week": c.day_of_week,
            "start_time": c.start_time,
            "end_time": c.end_time,
            "difficulty": c.difficulty.value if c.difficulty else "medium",
        }
        for c in courses
    ]

    # Get preferences
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    preferences = {
        "study_start_time": prefs.study_start_time if prefs else "08:00",
        "study_end_time": prefs.study_end_time if prefs else "22:00",
        "min_break_minutes": prefs.min_break_minutes if prefs else 15,
        "max_study_block_minutes": prefs.max_study_block_minutes if prefs else 90,
        "free_weekend": prefs.free_weekend if prefs else False,
        "free_saturday": prefs.free_saturday if prefs else False,
        "free_sunday": prefs.free_sunday if prefs else True,
        "available_slots": prefs.available_slots if prefs and prefs.available_slots else {},
    }

    # Generate plan
    try:
        plan_data = generate_study_plan(courses_data, preferences, variant=data.variant)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erreur interne: {str(e)}")

    if not plan_data:
        raise HTTPException(status_code=422, detail="Could not generate a valid study plan")

    # Save plan
    study_plan = StudyPlan(
        user_id=user.id,
        schedule_id=schedule.id,
        name=f"Planning d'étude - Variante {data.variant}",
        variant=data.variant,
        plan_data=plan_data,
    )
    db.add(study_plan)
    db.commit()
    db.refresh(study_plan)
    return study_plan


@router.get("/plans", response_model=list[StudyPlanResponse])
def list_plans(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plans = (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user.id)
        .order_by(StudyPlan.created_at.desc())
        .all()
    )
    return plans


@router.get("/plans/{plan_id}", response_model=StudyPlanResponse)
def get_plan(
    plan_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = (
        db.query(StudyPlan)
        .filter(StudyPlan.id == plan_id, StudyPlan.user_id == user.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan


@router.delete("/plans/{plan_id}", status_code=204)
def delete_plan(
    plan_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = (
        db.query(StudyPlan)
        .filter(StudyPlan.id == plan_id, StudyPlan.user_id == user.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    db.delete(plan)
    db.commit()
