import sys, pypdfium2 as pdfium
from PIL import ImageChops
a, b = pdfium.PdfDocument(sys.argv[1]), pdfium.PdfDocument(sys.argv[2])
print("pages", len(a), len(b))
same = len(a) == len(b)
for i in range(min(len(a), len(b))):
    ia, ib = a[i].render(scale=100/72).to_pil().convert("RGB"), b[i].render(scale=100/72).to_pil().convert("RGB")
    d = ImageChops.difference(ia, ib).getbbox() if ia.size == ib.size else "size differs"
    print("page", i+1, "identical" if d is None else f"DIFF {d}")
    same &= d is None
print("PIXEL-IDENTICAL" if same else "DIFFERENT"); sys.exit(0 if same else 1)
