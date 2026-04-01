"""Debug script: inspect what pdfplumber sees in the uploaded PDF."""
import sys, json
sys.path.insert(0, ".")
import pdfplumber

PDF = sys.argv[1] if len(sys.argv) > 1 else "uploads/1f693db94a224c43a86f50febf3f9341.pdf"

with pdfplumber.open(PDF) as pdf:
    for pi, page in enumerate(pdf.pages):
        print(f"\n=== PAGE {pi} ({page.width}x{page.height}) ===")

        # 1. Words with coordinates
        words = page.extract_words(extra_attrs=["size"])
        print(f"\n--- {len(words)} words ---")
        for w in words[:80]:
            print(f"  x0={w['x0']:6.1f}  top={w['top']:6.1f}  text={w['text']!r}")
        if len(words) > 80:
            print(f"  ... ({len(words)-80} more words)")

        # 2. Check for day names
        DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"]
        found_days = [(w["text"], w["x0"], w["top"]) for w in words if w["text"].lower().strip() in DAYS]
        print(f"\n--- Day headers found: {found_days} ---")

        # 3. Tables
        tables = page.extract_tables()
        print(f"\n--- {len(tables)} table(s) ---")
        for ti, t in enumerate(tables):
            print(f"  Table {ti}: {len(t)} rows, {len(t[0]) if t else 0} cols")
            if t:
                for ri, row in enumerate(t[:3]):
                    print(f"    row {ri}: {row}")
                if len(t) > 3:
                    print(f"    ... ({len(t)-3} more rows)")

        # 4. Raw text (first 500 chars)
        text = page.extract_text() or ""
        print(f"\n--- Raw text ({len(text)} chars) ---")
        print(text[:500])
