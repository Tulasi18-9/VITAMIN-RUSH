"""Turns an uploaded report into lines of text. Runs as its own short-lived process, see report_upload.py.

Reads the file from stdin and prints one line of JSON, so an unsafe or broken file can only stop this process.
Nothing is written to disk. Usage: python -I report_reader.py <tessdata folder>
"""

import io
import json
import sys

import pymupdf
from PIL import Image, ImageOps

MAX_PAGES = 20
MAX_OCR_PAGES = 6
MAX_PIXELS = 50_000_000
OCR_DPI = 200
LONGEST_SIDE = 3500


class ReadError(Exception):
    pass


def to_rows(words: list[tuple]) -> list[str]:
    """Joins words that sit on the same line, even when a photo is slightly tilted."""
    rows: list[list[tuple]] = []
    for word in sorted(words, key=lambda w: w[0]):
        middle, height = (word[1] + word[3]) / 2, word[3] - word[1]
        nearest = min(rows, key=lambda r: abs((r[-1][1] + r[-1][3]) / 2 - middle), default=None)
        if nearest and abs((nearest[-1][1] + nearest[-1][3]) / 2 - middle) < height * 0.5:
            nearest.append(word)
        else:
            rows.append([word])
    rows.sort(key=lambda r: r[0][1])
    return [" ".join(w[4] for w in row) for row in rows]


def ocr(image: Image.Image, tessdata: str) -> list[str]:
    image = ImageOps.autocontrast(ImageOps.grayscale(image))
    longest = max(image.size)
    if longest > LONGEST_SIDE:
        image.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
    elif longest < 1500:  # small text reads better when enlarged
        image = image.resize((image.width * 2, image.height * 2))
    png = io.BytesIO()
    image.save(png, "PNG")
    with pymupdf.open() as doc:
        page = doc.new_page(width=image.width * 72 / OCR_DPI, height=image.height * 72 / OCR_DPI)
        page.insert_image(page.rect, stream=png.getvalue())
        text = page.get_textpage_ocr(language="eng", dpi=OCR_DPI, full=True, tessdata=tessdata)
        return to_rows(page.get_text("words", textpage=text))


def read_pdf(data: bytes, tessdata: str) -> dict:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            raise ReadError("locked")
        if doc.page_count > MAX_PAGES:
            raise ReadError("too_long")
        rows, scanned = [], 0
        for page in doc:
            words = [(*(pymupdf.Rect(w[:4]) * page.rotation_matrix), w[4]) for w in page.get_text("words")]
            if sum(len(w[4]) for w in words) >= 40:
                rows += to_rows(words)
                continue
            scanned += 1
            if scanned > MAX_OCR_PAGES:
                raise ReadError("too_many_scans")
            dpi = max(1, min(OCR_DPI, int(72 * LONGEST_SIDE / max(page.rect.width, page.rect.height, 1))))
            pixels = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
            rows += ocr(Image.frombytes("L", (pixels.width, pixels.height), pixels.samples), tessdata)
        return {"read_by": "ocr" if scanned else "text", "rows": rows}


def read_image(data: bytes, tessdata: str) -> dict:
    with Image.open(io.BytesIO(data), formats=("JPEG", "PNG")) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ReadError("too_big")
        if image.mode in ("RGBA", "LA", "P"):  # transparent areas become white paper
            image = image.convert("RGBA")
            image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), image)
        return {"read_by": "ocr", "rows": ocr(ImageOps.exif_transpose(image), tessdata)}


def main() -> None:
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    data = sys.stdin.buffer.read()
    try:
        result = (read_pdf if data.startswith(b"%PDF-") else read_image)(data, sys.argv[1])
    except ReadError as error:
        result = {"error": str(error)}
    except Exception:  # any library error means the file cannot be read. Its text must not reach the logs.
        result = {"error": "unreadable"}
    print("\n" + json.dumps(result))


if __name__ == "__main__":
    main()
