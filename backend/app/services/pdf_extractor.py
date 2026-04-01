"""
PDF extraction service for course schedules.

Handles the visual grid timetable format used by Tunisian universities
(and similar institutions), where:
  - Columns = days of the week (Lundi … Samedi)
  - Each cell contains: start time, course name, teacher, type badge, room, duration

Strategy (coordinate-based):
  1. Detect day-header words to build column x-ranges.
  2. Within each column, sort all words by Y then group them whenever a time
     pattern is encountered (that time starts a new course block).
  3. Parse each block: first non-trivial line → name, next → teacher,
     room-like token → room, numeric token → duration.
  4. Fallback to a simpler full-page text scan if the coordinate pass yields
     nothing (handles linear / list-style PDFs).
  5. If the PDF is image-based (0 chars), OCR with rapidocr then apply the
     same coordinate logic on OCR output.
"""
import re
from typing import Optional
import pdfplumber

# ── Day name mappings ────────────────────────────────────────────────────────
DAYS_FR = {
    "lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3,
    "vendredi": 4, "samedi": 5, "dimanche": 6,
}
DAYS_EN = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}
ALL_DAYS = {**DAYS_FR, **DAYS_EN}

# Matches "08:30", "8h30", "10H00", "13.00"
_TIME_RE = re.compile(r"^(\d{1,2})[hH:.](\d{2})$")
# Matches loose times embedded in longer strings ("de 08:30 à 10:00")
_TIME_LOOSE = re.compile(r"(\d{1,2})[hH:.](\d{2})")
# Pure integer (duration in minutes or short codes)
_INT_RE = re.compile(r"^\d{2,3}$")
# Room-like tokens: Lab, BIB, GS, S04, A1, LAB G, salle…
_ROOM_RE = re.compile(
    r"^(Lab\s*[A-Z]?|BIB\s*\d*|GS\s*\d+|S\s*\d{1,2}|A\s*\d+|LAB\s*[A-Z]|"
    r"salle|amphi|TD\s*\d+|TP\s*\d+)\b",
    re.IGNORECASE,
)
# Type badges to skip
_BADGE_RE = re.compile(r"^(TP|TD|C|CC|DS|TP/TD)$", re.IGNORECASE)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _parse_time_strict(text: str) -> Optional[str]:
    """Parse an exact time token like '08:30' or '8h00'."""
    m = _TIME_RE.match(text.strip())
    if m:
        h, mn = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 23 and 0 <= mn <= 59:
            return f"{h:02d}:{mn:02d}"
    return None


def _parse_time_loose(text: str) -> Optional[str]:
    """Extract first time found anywhere in a string."""
    m = _TIME_LOOSE.search(text)
    if m:
        h, mn = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 23 and 0 <= mn <= 59:
            return f"{h:02d}:{mn:02d}"
    return None


def _add_minutes(time_str: str, minutes: int) -> str:
    h, m = map(int, time_str.split(":"))
    total = h * 60 + m + minutes
    return f"{total // 60:02d}:{total % 60:02d}"


def _time_diff_minutes(start: str, end: str) -> int:
    h1, m1 = map(int, start.split(":"))
    h2, m2 = map(int, end.split(":"))
    return (h2 * 60 + m2) - (h1 * 60 + m1)


def _group_words_into_lines(words: list, y_gap: float = 4.0) -> list[str]:
    """Sort words by position and merge into text lines."""
    if not words:
        return []
    words = sorted(words, key=lambda w: (round(w["top"] / y_gap), w["x0"]))
    lines: list[str] = []
    current: list[str] = []
    last_y = words[0]["top"]
    for w in words:
        if abs(w["top"] - last_y) > y_gap:
            line = " ".join(current).strip()
            if line:
                lines.append(line)
            current = []
        current.append(w["text"])
        last_y = w["top"]
    if current:
        line = " ".join(current).strip()
        if line:
            lines.append(line)
    return lines


def _parse_course_block(
    lines: list[str], day: int, start_time: str
) -> Optional[dict]:
    """Turn a list of text lines (one cell) into a course dict."""
    name = teacher = room = None
    duration = 90

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if _BADGE_RE.match(line):
            continue
        # Skip OCR noise: very short numeric tokens, pipe characters, etc.
        if re.match(r"^[\d|:.\s]{1,5}$", line):
            # Could be duration (90, 120) or OCR garbage (06, 0:00|)
            clean = re.sub(r"[^0-9]", "", line)
            if clean in ("90", "120", "60", "180"):
                duration = int(clean)
            continue
        if _INT_RE.match(line):
            val = int(line)
            if val in (60, 90, 120, 180):
                duration = val
            continue
        rm = _ROOM_RE.match(line)
        if rm:
            if room is None:
                # Extract just the room part; remainder may be duration
                room = rm.group(0).strip()
                rest = line[rm.end():].strip()
                if rest and re.match(r"^\d{2,3}$", rest):
                    val = int(rest)
                    if val in (60, 90, 120, 180):
                        duration = val
            continue
        # Skip time-like OCR artifacts
        if _parse_time_strict(line) or _parse_time_loose(line):
            continue
        # First real text → name, second → teacher
        if name is None and len(line) > 2:
            name = line
        elif teacher is None and len(line) > 2:
            teacher = line

    if not name:
        return None

    return {
        "name": name,
        "day_of_week": day,
        "start_time": start_time,
        "end_time": _add_minutes(start_time, duration),
        "room": room,
        "teacher": teacher,
    }


# ── Main coordinate-based extractor ─────────────────────────────────────────

def _extract_by_coordinates(page) -> list[dict]:
    """
    Extract courses from a visual grid timetable using word bounding boxes.
    Works for the standard Tunisian university timetable format.
    """
    words = page.extract_words(extra_attrs=["size"])
    if not words:
        return []

    # ── 1. Find day headers (Lundi, Mardi, …) --------------------------------
    header_words = [
        w for w in words if w["text"].lower().strip() in ALL_DAYS
    ]
    if not header_words:
        return []

    # Sort by x position
    header_words.sort(key=lambda w: w["x0"])
    # Centre x of each day column
    day_centres = [(ALL_DAYS[w["text"].lower().strip()], (w["x0"] + w["x1"]) / 2)
                   for w in header_words]

    # Build (day, x_left, x_right) boundaries
    col_bounds: list[tuple] = []
    for i, (day_num, cx) in enumerate(day_centres):
        x_left = (day_centres[i - 1][1] + cx) / 2 if i > 0 else 0.0
        x_right = (cx + day_centres[i + 1][1]) / 2 if i < len(day_centres) - 1 else float(page.width)
        col_bounds.append((day_num, x_left, x_right))

    # Bottom y of the header band (skip anything above it)
    header_y_bottom = max(w["bottom"] for w in header_words) + 2

    # ── 2. Assign every non-header word to a day column ----------------------
    col_words: dict[int, list] = {c[0]: [] for c in col_bounds}
    for w in words:
        if w["top"] < header_y_bottom:
            continue  # skip header row
        wx = (w["x0"] + w["x1"]) / 2
        for day_num, xl, xr in col_bounds:
            if xl <= wx <= xr:
                col_words[day_num].append(w)
                break

    # ── 3. Within each column, find course blocks delimited by time tokens ---
    courses: list[dict] = []

    for day_num, xl, xr in col_bounds:
        cwords = sorted(col_words[day_num], key=lambda w: (w["top"], w["x0"]))

        current_time: Optional[str] = None
        block: list = []

        for w in cwords:
            t = _parse_time_strict(w["text"])
            if t:
                # Flush previous block
                if current_time and block:
                    lines = _group_words_into_lines(block)
                    course = _parse_course_block(lines, day_num, current_time)
                    if course:
                        courses.append(course)
                current_time = t
                block = []
            else:
                if current_time:
                    block.append(w)

        # Flush last block
        if current_time and block:
            lines = _group_words_into_lines(block)
            course = _parse_course_block(lines, day_num, current_time)
            if course:
                courses.append(course)

    return courses


# ── Fallback: pdfplumber table extractor ────────────────────────────────────

def _extract_by_tables(page) -> list[dict]:
    """Standard table extraction for list/grid PDFs with explicit borders."""
    courses: list[dict] = []
    tables = page.extract_tables()

    for table in tables:
        if not table or len(table) < 2:
            continue
        headers = [str(c).lower().strip() if c else "" for c in table[0]]

        # Map column indices
        day_col = name_col = start_col = end_col = room_col = teacher_col = None
        for i, h in enumerate(headers):
            if any(d in h for d in ["jour", "day"]):
                day_col = i
            elif any(x in h for x in ["matière", "matiere", "cours", "subject", "module"]):
                name_col = i
            elif any(x in h for x in ["début", "debut", "start", "heure début"]):
                start_col = i
            elif any(x in h for x in ["fin", "end", "heure fin"]):
                end_col = i
            elif any(x in h for x in ["salle", "room", "local"]):
                room_col = i
            elif any(x in h for x in ["prof", "enseignant", "teacher", "intervenant"]):
                teacher_col = i

        if day_col is not None and name_col is not None:
            for row in table[1:]:
                if not row:
                    continue
                day = None
                day_text = str(row[day_col]) if row[day_col] else ""
                day_lower = day_text.lower().strip()
                for dname, dnum in ALL_DAYS.items():
                    if dname in day_lower:
                        day = dnum
                        break
                name = str(row[name_col]).strip() if name_col < len(row) and row[name_col] else ""
                if not name or day is None:
                    continue
                start = _parse_time_loose(str(row[start_col])) if start_col and start_col < len(row) and row[start_col] else None
                end = _parse_time_loose(str(row[end_col])) if end_col and end_col < len(row) and row[end_col] else None
                room = str(row[room_col]).strip() if room_col and room_col < len(row) and row[room_col] else None
                teacher = str(row[teacher_col]).strip() if teacher_col and teacher_col < len(row) and row[teacher_col] else None
                courses.append({
                    "name": name,
                    "day_of_week": day,
                    "start_time": start or "08:00",
                    "end_time": end or "10:00",
                    "room": room,
                    "teacher": teacher,
                })

        else:
            # Grid where columns are days
            day_cols: dict[int, int] = {}
            for i, h in enumerate(headers):
                for dname, dnum in ALL_DAYS.items():
                    if dname in h:
                        day_cols[i] = dnum
            if not day_cols:
                continue

            for row in table[1:]:
                if not row:
                    continue
                time_text = str(row[0]) if row[0] else ""
                start = _parse_time_loose(time_text)
                for col_i, day_num in day_cols.items():
                    if col_i >= len(row) or not row[col_i]:
                        continue
                    cell = str(row[col_i]).strip()
                    if not cell or cell.lower() in ("none", "-", ""):
                        continue
                    cell_start = _parse_time_loose(cell) or start
                    # Strip time from name
                    name = _TIME_LOOSE.sub("", cell).strip(" -–\n\r\t")
                    if name and len(name) > 2:
                        end = _add_minutes(cell_start, 90) if cell_start else "10:00"
                        courses.append({
                            "name": name,
                            "day_of_week": day_num,
                            "start_time": cell_start or "08:00",
                            "end_time": end,
                            "room": None,
                            "teacher": None,
                        })

    return courses


# ── Fallback: raw text scan ──────────────────────────────────────────────────

def _extract_by_text(pdf: pdfplumber.PDF) -> list[dict]:
    """Last-resort extraction from raw text (linear / non-grid PDFs)."""
    courses: list[dict] = []
    full_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    current_day: Optional[int] = None

    for line in full_text.split("\n"):
        line = line.strip()
        if not line:
            continue
        ll = line.lower()
        for dname, dnum in ALL_DAYS.items():
            if dname in ll:
                current_day = dnum
                break
        times = _TIME_LOOSE.findall(line)
        if len(times) >= 2 and current_day is not None:
            start = f"{int(times[0][0]):02d}:{int(times[0][1]):02d}"
            end = f"{int(times[1][0]):02d}:{int(times[1][1]):02d}"
            name = _TIME_LOOSE.sub("", line).strip(" -–:|\t")
            for d in ALL_DAYS:
                name = re.sub(re.escape(d), "", name, flags=re.IGNORECASE).strip()
            if name and len(name) > 1:
                courses.append({
                    "name": name,
                    "day_of_week": current_day,
                    "start_time": start,
                    "end_time": end,
                    "room": None,
                    "teacher": None,
                })

    return courses


# ── OCR-based extractor (image PDFs) ─────────────────────────────────────────

def _is_image_pdf(file_path: str) -> bool:
    """Check if the PDF has no selectable text (image-only)."""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            if page.chars:
                return False
    return True


def _ocr_to_words(file_path: str) -> list[dict]:
    """
    Use PyMuPDF + rapidocr to convert an image PDF into a list of word dicts
    compatible with _extract_by_coordinates (keys: text, x0, x1, top, bottom).
    """
    try:
        import fitz  # PyMuPDF
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        return []

    pdf = fitz.open(file_path)
    all_words: list[dict] = []

    for page_idx in range(len(pdf)):
        fitz_page = pdf[page_idx]
        # Get original pdfplumber page dimensions for coordinate scaling
        with pdfplumber.open(file_path) as ppdf:
            pp = ppdf.pages[page_idx]
            target_w, target_h = float(pp.width), float(pp.height)

        # Render at 2x for better OCR
        mat = fitz.Matrix(2.0, 2.0)
        pix = fitz_page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")
        render_w, render_h = pix.width, pix.height

        # Scale factors: OCR coords → pdfplumber coords
        sx = target_w / render_w
        sy = target_h / render_h

        ocr = RapidOCR()
        result, _ = ocr(img_bytes)
        if not result:
            continue

        for bbox, text, confidence in result:
            if float(confidence) < 0.35:
                continue
            # bbox: [[x0,y0],[x1,y0],[x1,y1],[x0,y1]]
            xs = [p[0] for p in bbox]
            ys = [p[1] for p in bbox]
            x0_raw = min(xs)
            x1_raw = max(xs)
            y0_raw = min(ys)
            y1_raw = max(ys)

            # Split multi-word OCR blocks into individual tokens
            tokens = text.strip().split()
            if not tokens:
                continue
            token_w = (x1_raw - x0_raw) / max(len(tokens), 1)
            for ti, tok in enumerate(tokens):
                all_words.append({
                    "text": tok,
                    "x0": (x0_raw + ti * token_w) * sx,
                    "x1": (x0_raw + (ti + 1) * token_w) * sx,
                    "top": y0_raw * sy,
                    "bottom": y1_raw * sy,
                })

    pdf.close()
    return all_words


def _extract_from_ocr_words(words: list[dict]) -> list[dict]:
    """
    Apply the same coordinate-based column+time-block logic used by
    _extract_by_coordinates, but on OCR-produced word dicts.
    """
    if not words:
        return []

    # ── 1. Find day headers ─────────────────────────────────────────────────
    header_words = [w for w in words if w["text"].lower().strip() in ALL_DAYS]
    if not header_words:
        return []

    header_words.sort(key=lambda w: w["x0"])
    day_centres = [
        (ALL_DAYS[w["text"].lower().strip()], (w["x0"] + w["x1"]) / 2)
        for w in header_words
    ]

    # De-duplicate days (OCR might detect the same day twice)
    seen_days: set = set()
    unique_centres = []
    for d, cx in day_centres:
        if d not in seen_days:
            seen_days.add(d)
            unique_centres.append((d, cx))
    day_centres = unique_centres

    page_width = max(w["x1"] for w in words)

    col_bounds: list[tuple] = []
    for i, (day_num, cx) in enumerate(day_centres):
        x_left = (day_centres[i - 1][1] + cx) / 2 if i > 0 else 0.0
        x_right = (cx + day_centres[i + 1][1]) / 2 if i < len(day_centres) - 1 else page_width + 10
        col_bounds.append((day_num, x_left, x_right))

    # Left margin: anything to the left of where the first day column starts
    # is y-axis labels (hour ticks: 08:00, 09:00, etc.)
    # Use x0 of the leftmost day header minus a small margin
    first_day_x0 = min(w["x0"] for w in header_words)
    left_margin = first_day_x0 * 0.65  # allow some tolerance

    header_y_bottom = max(w["bottom"] for w in header_words) + 2

    # ── 2. Assign words to day columns ──────────────────────────────────────
    col_words: dict[int, list] = {c[0]: [] for c in col_bounds}
    for w in words:
        if w["top"] < header_y_bottom:
            continue
        # Skip left-margin axis labels (hour ticks: 08:00, 09:00, etc.)
        if w["x1"] < left_margin:
            continue
        wx = (w["x0"] + w["x1"]) / 2
        for day_num, xl, xr in col_bounds:
            if xl <= wx <= xr:
                col_words[day_num].append(w)
                break

    # ── 3. Group by time tokens ─────────────────────────────────────────────
    # OCR sometimes drops colon: "0830" → "08:30", "1330" → "13:30"
    # OCR sometimes garbles: "08:30" → "0:80" (colon shifted, digit lost)
    _COMMON_SLOT_TIMES = [
        "08:00", "08:30", "09:00", "09:30", "10:00", "10:30",
        "11:00", "11:30", "12:00", "12:30", "13:00", "13:30",
        "14:00", "14:30", "15:00", "15:30", "16:00", "16:30",
        "17:00", "17:30", "18:00",
    ]

    def _fix_ocr_time(text: str) -> Optional[str]:
        t = _parse_time_strict(text)
        if t:
            return t
        stripped = re.sub(r"[^0-9]", "", text.strip())
        # Try 4-digit raw: "0830"
        if len(stripped) == 4:
            h, mn = int(stripped[:2]), int(stripped[2:])
            if 6 <= h <= 22 and 0 <= mn <= 59:
                return f"{h:02d}:{mn:02d}"
        # Try 3-digit garbled OCR: "080" from "08:00", "083" from "08:30"
        if len(stripped) == 3:
            # Try H:MM (e.g., "830" → 8:30)
            h1, mn1 = int(stripped[0]), int(stripped[1:])
            if 6 <= h1 <= 9 and 0 <= mn1 <= 59:
                return f"0{h1}:{mn1:02d}"
            # Try HH:M0 (e.g., "080" → 08:00, "133" → 13:30)
            h2 = int(stripped[:2])
            mn2 = int(stripped[2]) * 10
            if 6 <= h2 <= 22 and mn2 in (0, 10, 20, 30, 40, 50):
                return f"{h2:02d}:{mn2:02d}"
        return None

    courses: list[dict] = []

    for day_num, xl, xr in col_bounds:
        cwords = sorted(col_words[day_num], key=lambda w: (w["top"], w["x0"]))

        current_time: Optional[str] = None
        block: list = []

        for w in cwords:
            t = _fix_ocr_time(w["text"])
            if t:
                if current_time and block:
                    lines = _group_words_into_lines(block, y_gap=3.0)
                    course = _parse_course_block(lines, day_num, current_time)
                    if course:
                        courses.append(course)
                current_time = t
                block = []
            else:
                if current_time:
                    block.append(w)

        # Flush last block
        if current_time and block:
            lines = _group_words_into_lines(block, y_gap=3.0)
            course = _parse_course_block(lines, day_num, current_time)
            if course:
                courses.append(course)

    return courses


# ── Public API ───────────────────────────────────────────────────────────────

def extract_courses_from_pdf(file_path: str) -> list[dict]:
    """
    Extract courses from a timetable PDF.

    Priority:
      1. Coordinate-based grid extraction  (native text PDFs)
      2. pdfplumber table extraction       (PDFs with bordered tables)
      3. OCR extraction                    (image-only PDFs)
      4. Raw text scan                     (simple linear PDFs)
    """
    # Fast check: is this an image PDF?
    image_pdf = _is_image_pdf(file_path)

    if not image_pdf:
        # Native text PDF
        with pdfplumber.open(file_path) as pdf:
            courses: list[dict] = []
            for page in pdf.pages:
                page_courses = _extract_by_coordinates(page)
                if not page_courses:
                    page_courses = _extract_by_tables(page)
                courses.extend(page_courses)

            if not courses:
                courses = _extract_by_text(pdf)
    else:
        # Image PDF → OCR
        ocr_words = _ocr_to_words(file_path)
        courses = _extract_from_ocr_words(ocr_words)

    # Deduplicate on (name, day, start_time)
    seen: set = set()
    unique: list[dict] = []
    for c in courses:
        key = (c["name"], c["day_of_week"], c["start_time"])
        if key not in seen:
            seen.add(key)
            unique.append(c)

    # Post-processing: snap OCR-garbled first-slot times to the majority
    # E.g., if 5 days start at 08:30 but one says 08:00, snap to 08:30.
    if unique:
        from collections import Counter
        first_slots = Counter()
        for c in unique:
            first_slots[c["start_time"]] += 1
        # Find the most common early-morning start (before 09:00)
        morning_starts = {t: n for t, n in first_slots.items() if t < "09:00"}
        if len(morning_starts) > 1:
            dominant = max(morning_starts, key=morning_starts.get)
            for c in unique:
                if c["start_time"] in morning_starts and c["start_time"] != dominant:
                    # Only snap if difference ≤ 30 minutes
                    h1, m1 = map(int, c["start_time"].split(":"))
                    h2, m2 = map(int, dominant.split(":"))
                    diff = abs((h1 * 60 + m1) - (h2 * 60 + m2))
                    if diff <= 30:
                        old_duration_mins = _time_diff_minutes(
                            c["start_time"], c["end_time"])
                        c["start_time"] = dominant
                        c["end_time"] = _add_minutes(dominant, old_duration_mins)

    return unique
