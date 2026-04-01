"""Test OCR extraction on the uploaded image PDF using rapidocr + PyMuPDF."""
import fitz  # PyMuPDF
from rapidocr_onnxruntime import RapidOCR
from PIL import Image
import io

# 1. Convert PDF page to high-res image using PyMuPDF
pdf = fitz.open("uploads/1f693db94a224c43a86f50febf3f9341.pdf")
page = pdf[0]
# Render at 2x resolution for better OCR accuracy
mat = fitz.Matrix(2.0, 2.0)
pix = page.get_pixmap(matrix=mat)
img_bytes = pix.tobytes("png")
pdf.close()

print(f"Image rendered: {pix.width}x{pix.height}")

# 2. Run OCR
ocr = RapidOCR()
result, elapse = ocr(img_bytes)

if not result:
    print("OCR returned no results!")
else:
    print(f"\n{len(result)} text blocks detected (elapsed: {elapse})\n")
    for i, item in enumerate(result):
        bbox, text, confidence = item
        # bbox is [[x0,y0],[x1,y1],[x2,y2],[x3,y3]]
        x0 = min(p[0] for p in bbox)
        y0 = min(p[1] for p in bbox)
        print(f"  [{i:3d}] x={float(x0):6.0f} y={float(y0):6.0f} conf={float(confidence):.2f}  {text!r}")
