import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User, PlanTier, CourseSchedule, StudyPlan
from app.schemas import UserResponse

router = APIRouter(prefix="/api", tags=["admin"])


# ── Schemas specific to admin ────────────────────────────────────────────────

class AdminUserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    language: str
    plan: str
    is_admin: bool
    is_active: bool
    created_at: datetime
    schedules_count: int
    plans_count: int

    class Config:
        from_attributes = True


class AdminStats(BaseModel):
    total_users: int
    premium_users: int
    free_users: int
    total_schedules: int
    total_plans: int


class PlanUpdateBody(BaseModel):
    plan: str  # "free" or "premium"


# ── Dependency ───────────────────────────────────────────────────────────────

def get_current_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user


# ── Bootstrap: no admin check (first-time promotion) ─────────────────────────

@router.post("/admin/promote_self", response_model=UserResponse)
def promote_self(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Make the current user an admin (bootstrap endpoint)."""
    user.is_admin = True
    db.commit()
    db.refresh(user)
    return user


# ── Self-service plan upgrade ─────────────────────────────────────────────────

@router.post("/account/upgrade", response_model=UserResponse)
def upgrade_plan(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upgrade the current user's plan to premium."""
    user.plan = PlanTier.PREMIUM
    db.commit()
    db.refresh(user)
    return user


# ── Admin — statistics ────────────────────────────────────────────────────────

@router.get("/admin/stats", response_model=AdminStats)
def get_stats(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(func.count(User.id)).scalar()
    premium_users = db.query(func.count(User.id)).filter(User.plan == PlanTier.PREMIUM).scalar()
    free_users = db.query(func.count(User.id)).filter(User.plan == PlanTier.FREE).scalar()
    total_schedules = db.query(func.count(CourseSchedule.id)).scalar()
    total_plans = db.query(func.count(StudyPlan.id)).scalar()
    return AdminStats(
        total_users=total_users,
        premium_users=premium_users,
        free_users=free_users,
        total_schedules=total_schedules,
        total_plans=total_plans,
    )


# ── Admin — users list ────────────────────────────────────────────────────────

@router.get("/admin/users", response_model=list[AdminUserResponse])
def list_users(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    result = []
    for u in users:
        result.append(AdminUserResponse(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            language=u.language,
            plan=u.plan.value if hasattr(u.plan, "value") else str(u.plan),
            is_admin=u.is_admin,
            is_active=u.is_active,
            created_at=u.created_at,
            schedules_count=len(u.schedules),
            plans_count=len(u.study_plans),
        ))
    return result


# ── Admin — change a user's plan ─────────────────────────────────────────────

@router.put("/admin/users/{user_id}/plan", response_model=AdminUserResponse)
def set_user_plan(
    user_id: uuid.UUID,
    body: PlanUpdateBody,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if body.plan not in ("free", "premium"):
        raise HTTPException(status_code=400, detail="Plan must be 'free' or 'premium'")
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.plan = PlanTier.PREMIUM if body.plan == "premium" else PlanTier.FREE
    db.commit()
    db.refresh(target)
    return AdminUserResponse(
        id=target.id,
        email=target.email,
        full_name=target.full_name,
        language=target.language,
        plan=target.plan.value if hasattr(target.plan, "value") else str(target.plan),
        is_admin=target.is_admin,
        is_active=target.is_active,
        created_at=target.created_at,
        schedules_count=len(target.schedules),
        plans_count=len(target.study_plans),
    )


# ── Admin — toggle admin status ───────────────────────────────────────────────

@router.put("/admin/users/{user_id}/toggle_admin", response_model=AdminUserResponse)
def toggle_admin(
    user_id: uuid.UUID,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot change your own admin status")
    target.is_admin = not target.is_admin
    db.commit()
    db.refresh(target)
    return AdminUserResponse(
        id=target.id,
        email=target.email,
        full_name=target.full_name,
        language=target.language,
        plan=target.plan.value if hasattr(target.plan, "value") else str(target.plan),
        is_admin=target.is_admin,
        is_active=target.is_active,
        created_at=target.created_at,
        schedules_count=len(target.schedules),
        plans_count=len(target.study_plans),
    )


# ── Admin — toggle active status ─────────────────────────────────────────────

@router.put("/admin/users/{user_id}/toggle_active", response_model=AdminUserResponse)
def toggle_active(
    user_id: uuid.UUID,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself")
    target.is_active = not target.is_active
    db.commit()
    db.refresh(target)
    return AdminUserResponse(
        id=target.id,
        email=target.email,
        full_name=target.full_name,
        language=target.language,
        plan=target.plan.value if hasattr(target.plan, "value") else str(target.plan),
        is_admin=target.is_admin,
        is_active=target.is_active,
        created_at=target.created_at,
        schedules_count=len(target.schedules),
        plans_count=len(target.study_plans),
    )
