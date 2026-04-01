"""
Quick test script – run with:
    python test_extract.py <path_to_pdf>
"""
import sys, json

sys.path.insert(0, ".")
from app.services.pdf_extractor import extract_courses_from_pdf

if len(sys.argv) < 2:
    print("Usage: python test_extract.py <path_to_your_timetable.pdf>")
    sys.exit(1)

pdf_path = sys.argv[1]
courses = extract_courses_from_pdf(pdf_path)

if not courses:
    print("Aucun cours extrait. Vérifiez que le PDF contient un emploi du temps en grille.")
else:
    DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    print(f"\n{len(courses)} cours extraits :\n")
    for c in sorted(courses, key=lambda x: (x["day_of_week"], x["start_time"])):
        day = DAYS[c["day_of_week"]] if c["day_of_week"] < len(DAYS) else str(c["day_of_week"])
        teacher = f" ({c['teacher']})" if c['teacher'] else ""
        room = f" @ {c['room']}" if c['room'] else ""
        print(f"  {day:10}  {c['start_time']}–{c['end_time']}  {c['name']}{teacher}{room}")

print()
