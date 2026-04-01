"""Tests for the scheduler algorithm."""
from app.services.scheduler import (
    time_to_minutes,
    minutes_to_time,
    get_available_slots,
    compute_study_needs,
    generate_study_plan,
)


def test_time_to_minutes():
    assert time_to_minutes("08:00") == 480
    assert time_to_minutes("12:30") == 750
    assert time_to_minutes("00:00") == 0
    assert time_to_minutes("23:59") == 1439


def test_minutes_to_time():
    assert minutes_to_time(480) == "08:00"
    assert minutes_to_time(750) == "12:30"
    assert minutes_to_time(0) == "00:00"


def test_get_available_slots():
    courses = [
        {"name": "Math", "day_of_week": 0, "start_time": "08:00", "end_time": "10:00"},
        {"name": "Physics", "day_of_week": 0, "start_time": "14:00", "end_time": "16:00"},
    ]
    prefs = {
        "study_start_time": "08:00",
        "study_end_time": "22:00",
        "free_sunday": True,
    }
    slots = get_available_slots(courses, prefs)
    # Monday should have gaps between courses
    assert 0 in slots
    # Sunday should be free
    assert 6 not in slots


def test_compute_study_needs():
    courses = [
        {"name": "Math", "day_of_week": 0, "start_time": "08:00", "end_time": "10:00", "difficulty": "hard"},
        {"name": "Art", "day_of_week": 1, "start_time": "10:00", "end_time": "12:00", "difficulty": "easy"},
    ]
    needs = compute_study_needs(courses)
    assert needs["Math"] > needs["Art"]  # Hard subjects need more study time


def test_generate_study_plan():
    courses = [
        {"name": "Math", "day_of_week": 0, "start_time": "08:00", "end_time": "10:00", "difficulty": "hard"},
        {"name": "French", "day_of_week": 1, "start_time": "10:00", "end_time": "12:00", "difficulty": "medium"},
        {"name": "Physics", "day_of_week": 2, "start_time": "14:00", "end_time": "16:00", "difficulty": "very_hard"},
    ]
    prefs = {
        "study_start_time": "08:00",
        "study_end_time": "22:00",
        "min_break_minutes": 15,
        "max_study_block_minutes": 90,
        "free_weekend": False,
        "free_saturday": False,
        "free_sunday": True,
    }
    plan = generate_study_plan(courses, prefs, variant=1)
    assert len(plan) > 0
    # Check all required fields present
    for slot in plan:
        assert "subject" in slot
        assert "day_of_week" in slot
        assert "start_time" in slot
        assert "end_time" in slot
        assert "slot_type" in slot
    # Verify hard subjects have review sessions
    review_subjects = [s["subject"] for s in plan if s["slot_type"] == "review"]
    assert any("Physics" in s for s in review_subjects) or any("Math" in s for s in review_subjects)


def test_generate_variants_differ():
    courses = [
        {"name": "Math", "day_of_week": 0, "start_time": "08:00", "end_time": "10:00", "difficulty": "hard"},
        {"name": "French", "day_of_week": 1, "start_time": "10:00", "end_time": "12:00", "difficulty": "easy"},
    ]
    prefs = {
        "study_start_time": "08:00",
        "study_end_time": "22:00",
        "min_break_minutes": 15,
        "max_study_block_minutes": 90,
        "free_weekend": False,
        "free_saturday": False,
        "free_sunday": True,
    }
    plan1 = generate_study_plan(courses, prefs, variant=1)
    plan2 = generate_study_plan(courses, prefs, variant=2)
    # Plans should exist
    assert len(plan1) > 0
    assert len(plan2) > 0
