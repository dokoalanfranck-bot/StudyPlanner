"""
Study schedule generation algorithm.
Uses heuristic optimization with difficulty weighting.
"""
import random
from typing import Optional


DIFFICULTY_WEIGHTS = {
    "easy": 1.0,
    "medium": 1.5,
    "hard": 2.5,
    "very_hard": 3.5,
}

DAY_NAMES = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def time_to_minutes(t: str) -> int:
    h, m = map(int, t.split(":"))
    return h * 60 + m


def minutes_to_time(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def get_available_slots(
    courses: list[dict],
    preferences: dict,
) -> dict[int, list[tuple[int, int]]]:
    """
    Compute available time slots per day (in minutes from midnight).
    Returns {day_of_week: [(start_min, end_min), ...]}
    
    If preferences['available_slots'] is provided, use those instead of computing from courses.
    """
    # If user has manually selected available slots, use those
    if preferences.get("available_slots"):
        available = {}
        for day_str, slots in preferences["available_slots"].items():
            day = int(day_str)
            available[day] = []
            for slot_range in slots:
                if '-' in str(slot_range):
                    start_str, end_str = str(slot_range).split('-')
                    start = time_to_minutes(start_str)
                    end = time_to_minutes(end_str)
                    available[day].append((start, end))
        return available
    
    # Otherwise, compute from courses
    study_start = time_to_minutes(preferences.get("study_start_time", "08:00"))
    study_end = time_to_minutes(preferences.get("study_end_time", "22:00"))
    # Handle midnight: "00:00" = 0 means end-of-day, treat as 24:00 = 1440
    if study_end == 0:
        study_end = 1440
    # If end <= start (e.g., 19:00-00:00 stored as 19:00-0), fix it
    if study_end <= study_start:
        study_end = 1440
    free_weekend = preferences.get("free_weekend", False)
    free_saturday = preferences.get("free_saturday", False)
    free_sunday = preferences.get("free_sunday", True)

    # Build occupied blocks per day
    occupied: dict[int, list[tuple[int, int]]] = {d: [] for d in range(7)}
    for c in courses:
        day = c["day_of_week"]
        start = time_to_minutes(c["start_time"])
        end = time_to_minutes(c["end_time"])
        # Add travel/transition buffer of 15 min
        occupied[day].append((start - 15, end + 15))

    available: dict[int, list[tuple[int, int]]] = {}
    for day in range(7):
        # Skip free days
        if free_weekend and day >= 5:
            continue
        if free_saturday and day == 5:
            continue
        if free_sunday and day == 6:
            continue

        # Sort occupied slots
        occ = sorted(occupied[day], key=lambda x: x[0])

        # Find gaps
        slots = []
        current = study_start
        for occ_start, occ_end in occ:
            occ_start = max(occ_start, study_start)
            occ_end = min(occ_end, study_end)
            if current < occ_start:
                slots.append((current, occ_start))
            current = max(current, occ_end)
        if current < study_end:
            slots.append((current, study_end))

        # Filter slots that are too short (< 30 min)
        slots = [(s, e) for s, e in slots if e - s >= 30]
        if slots:
            available[day] = slots

    return available


def compute_study_needs(courses: list[dict]) -> dict[str, float]:
    """
    Compute how many study minutes each subject needs per week.
    Based on course duration * difficulty weight.
    """
    needs: dict[str, float] = {}
    for c in courses:
        name = c["name"]
        duration = time_to_minutes(c["end_time"]) - time_to_minutes(c["start_time"])
        weight = DIFFICULTY_WEIGHTS.get(c.get("difficulty", "medium"), 1.5)
        # Study time = course_duration * weight_factor * 0.5
        study_minutes = duration * weight * 0.5
        needs[name] = needs.get(name, 0) + study_minutes
    return needs


def generate_study_plan(
    courses: list[dict],
    preferences: dict,
    variant: int = 1,
) -> list[dict]:
    """
    Generate a study plan that distributes study sessions across available slots.
    
    Strategy:
    1. Calculate study needs per subject (weighted by difficulty).
    2. Find available time slots (excluding course hours).
    3. Distribute study sessions, prioritizing harder subjects.
    4. Insert breaks between study blocks.
    5. Variant parameter adds randomization for alternative plans.
    """
    random.seed(42 + variant)

    max_block = preferences.get("max_study_block_minutes", 90)
    min_break = preferences.get("min_break_minutes", 15)

    available = get_available_slots(courses, preferences)
    needs = compute_study_needs(courses)

    if not needs or not available:
        return []

    # Sort subjects by need (descending) for priority placement
    subjects_sorted = sorted(needs.items(), key=lambda x: -x[1])

    # For variants, shuffle partially
    if variant > 1:
        random.shuffle(subjects_sorted)
        # But keep hard subjects near the top
        subjects_sorted.sort(key=lambda x: -x[1] * random.uniform(0.7, 1.3))

    plan: list[dict] = []
    remaining_needs = {s: n for s, n in subjects_sorted}
    remaining_slots = {d: list(slots) for d, slots in available.items()}

    # Spread study across the week
    days_order = sorted(remaining_slots.keys())
    if variant > 1:
        random.shuffle(days_order)

    # Round-robin allocation
    iteration = 0
    max_iterations = 500
    while any(v > 10 for v in remaining_needs.values()) and iteration < max_iterations:
        iteration += 1
        placed = False

        for subject, _ in subjects_sorted:
            if remaining_needs.get(subject, 0) <= 10:
                continue

            for day in days_order:
                if day not in remaining_slots or not remaining_slots[day]:
                    continue

                slot_start, slot_end = remaining_slots[day][0]
                slot_duration = slot_end - slot_start

                if slot_duration < 30:
                    remaining_slots[day].pop(0)
                    continue

                # Determine block size
                study_time = min(max_block, slot_duration - min_break, int(remaining_needs[subject]))
                study_time = max(30, study_time)  # Minimum 30 min

                if study_time > slot_duration:
                    continue

                # Place study block
                difficulty = "medium"
                for c in courses:
                    if c["name"] == subject:
                        difficulty = c.get("difficulty", "medium")
                        break

                plan.append({
                    "subject": subject,
                    "day_of_week": day,
                    "start_time": minutes_to_time(slot_start),
                    "end_time": minutes_to_time(slot_start + study_time),
                    "slot_type": "study",
                    "difficulty": difficulty,
                })

                # Add break after study
                break_end = slot_start + study_time + min_break
                new_slot_start = break_end

                if new_slot_start < slot_end - 30:
                    # Insert break
                    plan.append({
                        "subject": "Pause",
                        "day_of_week": day,
                        "start_time": minutes_to_time(slot_start + study_time),
                        "end_time": minutes_to_time(break_end),
                        "slot_type": "break",
                        "difficulty": "easy",
                    })
                    remaining_slots[day][0] = (new_slot_start, slot_end)
                else:
                    remaining_slots[day].pop(0)

                remaining_needs[subject] -= study_time
                placed = True
                break

            if placed:
                break

        if not placed:
            break

    # Add review sessions for hard subjects on weekend or light days
    for subject, need in needs.items():
        difficulty = "medium"
        for c in courses:
            if c["name"] == subject:
                difficulty = c.get("difficulty", "medium")
                break
        if difficulty in ("hard", "very_hard"):
            # Find a day with remaining slots
            for day in days_order:
                if day not in remaining_slots or not remaining_slots[day]:
                    continue
                slot_start, slot_end = remaining_slots[day][0]
                if slot_end - slot_start >= 30:
                    review_time = min(45, slot_end - slot_start)
                    plan.append({
                        "subject": f"Révision: {subject}",
                        "day_of_week": day,
                        "start_time": minutes_to_time(slot_start),
                        "end_time": minutes_to_time(slot_start + review_time),
                        "slot_type": "review",
                        "difficulty": difficulty,
                    })
                    new_start = slot_start + review_time + min_break
                    if new_start < slot_end - 30:
                        remaining_slots[day][0] = (new_start, slot_end)
                    else:
                        remaining_slots[day].pop(0)
                    break

    # Sort plan by day, then start time
    plan.sort(key=lambda x: (x["day_of_week"], x["start_time"]))

    return plan
