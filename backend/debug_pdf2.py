import pdfplumber

with pdfplumber.open("uploads/1f693db94a224c43a86f50febf3f9341.pdf") as pdf:
    page = pdf.pages[0]
    print("Page size:", page.width, "x", page.height)
    print("Images:", len(page.images))
    for i, img in enumerate(page.images[:5]):
        print("  img", i, ": x0=", img["x0"], "top=", img["top"], "w=", img["width"], "h=", img["height"])
    print("Chars:", len(page.chars))
    print("Objects keys:", list(page.objects.keys()))
    for k, v in page.objects.items():
        print(" ", k, ":", len(v), "items")
