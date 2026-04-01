"""Try PyMuPDF text extraction on the uploaded PDF."""
import fitz  # PyMuPDF

pdf = fitz.open("uploads/1f693db94a224c43a86f50febf3f9341.pdf")
page = pdf[0]

# Method 1: get_text()
text = page.get_text()
print("=== get_text() ===")
print(repr(text[:500]) if text else "(empty)")
print(f"Length: {len(text)}")

# Method 2: get_text("dict") - structured
d = page.get_text("dict")
print(f"\n=== Structured: {len(d.get('blocks',[]))} blocks ===")
for bi, block in enumerate(d.get("blocks", [])[:5]):
    btype = block.get("type", -1)
    if btype == 0:  # text block
        for line in block.get("lines", [])[:3]:
            spans_text = " ".join(s["text"] for s in line.get("spans", []))
            print(f"  block {bi} text: {spans_text!r}")
    elif btype == 1:  # image block
        print(f"  block {bi} IMAGE: {block.get('width',0)}x{block.get('height',0)}")

# Method 3: get_text("words") - words with coordinates
words = page.get_text("words")
print(f"\n=== Words: {len(words)} ===")
for w in words[:20]:
    print(f"  x0={w[0]:.1f} y0={w[1]:.1f} x1={w[2]:.1f} y1={w[3]:.1f} text={w[4]!r}")

pdf.close()
