"""
Standalone test script for the OCR + NRIC parsing pipeline.
Tests the fake Malaysian IC: 550106-12-5821 (Rowan Sebastian Atkinson)

Usage: python3 test_ic_pipeline.py
"""
import sys
import os
import json
import logging

# Add project root to path
sys.path.insert(0, "/home/user/simple-ocr-ekyc")

# Suppress SQLAlchemy noise — we're not using the DB here
os.environ.setdefault("MYSQL_PASSWORD", "test")

logging.basicConfig(level=logging.WARNING)

# ─────────────────────────────────────────────
# 1. Create a synthetic IC image using Pillow
# ─────────────────────────────────────────────
from PIL import Image, ImageDraw, ImageFont
import tempfile

def create_fake_ic_image() -> str:
    """Render a fake Malaysian IC card as a PNG and return its path."""
    W, H = 856, 540  # Standard ID-1 card ratio at 150dpi
    img = Image.new("RGB", (W, H), color=(168, 218, 220))  # teal background

    draw = ImageDraw.Draw(img)

    # Attempt to use a proper font; fall back to default
    try:
        font_bold  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        font_ic    = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
    except Exception:
        font_bold = font_large = font_small = font_ic = ImageFont.load_default()

    BLACK = (0, 0, 0)
    DARK  = (20, 20, 80)
    RED   = (180, 0, 0)

    # Header
    draw.rectangle([0, 0, W, 70], fill=(10, 30, 120))
    draw.text((20, 10),  "KAD PENGENALAN",  font=font_bold,  fill=(255, 255, 255))
    draw.text((20, 38),  "MALAYSIA",         font=font_large, fill=(255, 220, 0))

    # MyKad label (top right)
    draw.text((700, 15), "MyKad", font=font_bold, fill=(255, 255, 255))

    # IC Number — most important field for the parser
    draw.text((20, 90), "550106-12-5821", font=font_ic, fill=DARK)

    # Name
    draw.text((20, 160), "ROWAN SEBASTIAN", font=font_bold, fill=BLACK)
    draw.text((20, 195), "ATKINSON",        font=font_bold, fill=BLACK)

    # Address
    draw.text((20, 260), "GDW KAMPUNG BAYANGAN", font=font_small, fill=BLACK)
    draw.text((20, 290), "80000 KENINGAU",        font=font_small, fill=BLACK)
    draw.text((20, 320), "SABAH",                  font=font_small, fill=BLACK)

    # Citizenship
    draw.text((20, 390), "WARGANEGARA", font=font_small, fill=BLACK)
    draw.text((20, 415), "KHUNSA",      font=font_small, fill=BLACK)

    # Save to a temp PNG
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name, "PNG", dpi=(150, 150))
    tmp.close()
    print(f"[INFO] Test IC image saved to: {tmp.name}")
    return tmp.name


# ─────────────────────────────────────────────
# 2. Run the Preprocessing Pipeline
# ─────────────────────────────────────────────
def run_preprocessing(image_path: str) -> str:
    from app.services.preprocessing.pipeline import ImagePreprocessingPipeline

    print("\n=== STEP 1: Image Preprocessing ===")
    pipeline = ImagePreprocessingPipeline()
    processed_path = pipeline.process(image_path)
    print(f"[OK]  Preprocessed image: {processed_path}")
    return processed_path


# ─────────────────────────────────────────────
# 3. Run Tesseract OCR
# ─────────────────────────────────────────────
def run_ocr(image_path: str) -> tuple[str, float]:
    import pytesseract
    import cv2

    # Use /usr/bin/tesseract and msa (Malay) instead of mys
    pytesseract.pytesseract.tesseract_cmd = "/usr/bin/tesseract"

    print("\n=== STEP 2: Tesseract OCR ===")
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Run with English + Malay (msa is the correct tessdata name)
    text = pytesseract.image_to_string(gray, lang="eng+msa", config="--oem 3 --psm 6")

    # Calculate average confidence
    data = pytesseract.image_to_data(gray, lang="eng+msa", config="--oem 3 --psm 6",
                                     output_type=pytesseract.Output.DICT)
    confs = [float(c) for c in data["conf"] if str(c).lstrip("-").isdigit() and float(c) > 0]
    avg_conf = sum(confs) / len(confs) / 100.0 if confs else 0.0

    print(f"[OK]  OCR confidence: {avg_conf:.2%}")
    print(f"\n--- Raw OCR Text ---\n{text}\n{'─'*40}")
    return text, avg_conf


# ─────────────────────────────────────────────
# 4. Parse NRIC Fields
# ─────────────────────────────────────────────
def run_nric_parser(ocr_text: str) -> dict:
    from app.services.parsing.nric import NRICParser

    print("\n=== STEP 3: NRIC Parsing ===")
    parser = NRICParser()
    result = parser.parse(ocr_text)
    return result


# ─────────────────────────────────────────────
# 5. Display Results
# ─────────────────────────────────────────────
def display_results(result: dict, confidence: float):
    print("\n╔══════════════════════════════════════╗")
    print("║         EXTRACTION RESULTS           ║")
    print("╚══════════════════════════════════════╝")

    expected = {
        "ic_number":     "550106-12-5821",
        "name":          "ROWAN SEBASTIAN ATKINSON",
        "date_of_birth": "1955-01-06",
        "gender":        "Female",          # SS=12, even → Female (KHUNSA on card)
        "state":         "Sabah",           # code 12
        "address":       "GDW KAMPUNG BAYANGAN 80000 KENINGAU SABAH",
        "is_valid":      False,         # fake IC — checksum digit should be 9, not 1
    }

    fields = [
        ("IC Number",     "ic_number"),
        ("Name",          "name"),
        ("Date of Birth", "date_of_birth"),
        ("Gender (SS)",   "gender"),
        ("State",         "state"),
        ("Address",       "address"),
        ("Valid IC",      "is_valid"),
    ]

    all_pass = True
    for label, key in fields:
        got  = result.get(key)
        exp  = expected.get(key)

        if got is None:
            status = "MISSING"
            all_pass = False
        elif key == "address":
            # Loose match — address OCR is often partial
            got_norm = str(got).upper().replace(",", "").replace("\n", " ").replace("  ", " ").strip()
            exp_norm = str(exp).upper().strip()
            # Check if any key part appears
            parts_found = sum(1 for p in ["KAMPUNG BAYANGAN", "KENINGAU", "SABAH"] if p in got_norm)
            status = "PASS" if parts_found >= 2 else f"PARTIAL ({parts_found}/3 parts)"
            if parts_found < 2:
                all_pass = False
        else:
            match = str(got).strip().upper() == str(exp).strip().upper()
            status = "PASS" if match else f"FAIL (got: {got!r}, expected: {exp!r})"
            if not match:
                all_pass = False

        pad = 18 - len(label)
        print(f"  {label}:{' '*pad}{status if 'PASS' in status or 'PARTIAL' in status else ''}"
              f"{'  ' + str(got) if 'PASS' in status or 'PARTIAL' in status else ''}"
              f"{'  ' + status if 'FAIL' in status or 'MISSING' in status else ''}")

    print(f"\n  OCR Confidence: {confidence:.2%}")
    print(f"\n  Overall: {'ALL TESTS PASSED' if all_pass else 'SOME TESTS FAILED'}")
    print("\n--- Full Parsed JSON ---")
    print(json.dumps(result, indent=2, default=str))


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 50)
    print("  Simple OCR eKYC — IC Pipeline Test")
    print("  Test subject: 550106-12-5821")
    print("  (Rowan Sebastian Atkinson — fake IC)")
    print("=" * 50)

    image_path = create_fake_ic_image()

    try:
        processed_path = run_preprocessing(image_path)
        ocr_text, confidence = run_ocr(processed_path)
        parsed = run_nric_parser(ocr_text)
        display_results(parsed, confidence)
    finally:
        # Cleanup temp files
        import os
        for p in [image_path, processed_path if 'processed_path' in dir() else None]:
            if p and os.path.exists(p):
                os.unlink(p)
