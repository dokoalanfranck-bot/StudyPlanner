"""Debug: dump all OCR words assigned to Samedi column."""
import sys
sys.path.insert(0, ".")
from app.services.pdf_extractor import _ocr_to_words, _extract_from_ocr_words, ALL_DAYS, _parse_time_strict
import re

pdf_path = sys.argv[1] if len(sys.argv) > 1 else "../Emploie de temps sem2.pdf"
words = _ocr_to_words(pdf_path)

# Find day headers
header_words = [w for w in words if w["text"].lower().strip() in ALL_DAYS]
header_words.sort(key=lambda w: w["x0"])

print("=== Day headers ===")
for w in header_words:
    print(f"  {w['text']:12} x0={w['x0']:.1f}  x1={w['x1']:.1f}  top={w['top']:.1f}")

day_centres = []
seen = set()
for w in header_words:
    d = ALL_DAYS[w["text"].lower().strip()]
    if d not in seen:
        seen.add(d)
        day_centres.append((d, (w["x0"] + w["x1"]) / 2))

page_width = max(w["x1"] for w in words)
col_bounds = []
for i, (day_num, cx) in enumerate(day_centres):
    x_left = (day_centres[i - 1][1] + cx) / 2 if i > 0 else 0.0
    x_right = (cx + day_centres[i + 1][1]) / 2 if i < len(day_centres) - 1 else page_width + 10
    col_bounds.append((day_num, x_left, x_right))

first_day_x0 = min(w["x0"] for w in header_words)
left_margin = first_day_x0 * 0.65

header_y_bottom = max(w["bottom"] for w in header_words) + 2

DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

# Print all words in Samedi column
samedi_num = ALL_DAYS["samedi"]
for day_num, xl, xr in col_bounds:
    if day_num != samedi_num:
        continue
    print(f"\n=== Samedi column: x=[{xl:.1f}, {xr:.1f}], left_margin={left_margin:.1f} ===")
    samedi_words = []
    for w in words:
        if w["top"] < header_y_bottom:
            continue
        if w["x1"] < left_margin:
            continue
        wx = (w["x0"] + w["x1"]) / 2
        if xl <= wx <= xr:
            samedi_words.append(w)
    
    samedi_words.sort(key=lambda w: (w["top"], w["x0"]))
    for w in samedi_words:
        is_time = _parse_time_strict(w["text"]) or re.match(r"^(\d{2})(\d{2})$", w["text"].strip())
        marker = " ⏰" if is_time else ""
        print(f"  y={w['top']:6.1f}  x=[{w['x0']:5.1f},{w['x1']:5.1f}]  '{w['text']}'{marker}")

# Also dump all words that contain "Framework" or "Samedi" nearby
print("\n=== All words containing 'Framework', 'Net', 'samedi' ===")
for w in words:
    if any(kw in w["text"].lower() for kw in ["framework", "net", "samedi"]):
        print(f"  y={w['top']:6.1f}  x=[{w['x0']:5.1f},{w['x1']:5.1f}]  '{w['text']}'")
