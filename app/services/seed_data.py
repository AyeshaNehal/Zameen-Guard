"""Synthetic Pakistani property document generator & canonical demo case seeder.

Generates crisp, realistic-looking Fard Malkiyat, Registry/Sale Deed, and Seller CNIC
images with prominent SAMPLE watermarks and generic placeholder shapes (never official
seals or real PII), along with pixel-accurate normalized bounding boxes in truth.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from app.config import CASES_DATA_DIR


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _draw_sample_watermark(img: Image.Image) -> Image.Image:
    overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = img.size
    font = _load_font(44, bold=True)
    text = "SAMPLE · SYNTHETIC DEMO"
    for y in range(120, h, 260):
        draw.text((w // 8, y), text, fill=(180, 35, 24, 34), font=font)
    rotated = overlay.rotate(24, expand=False, center=(w // 2, h // 2))
    combined = Image.alpha_composite(img.convert("RGBA"), rotated)
    return combined.convert("RGB")


def _render_document_image(
    out_path: Path,
    doc_type: str,
    header_title: str,
    subtitle: str,
    rows: list[tuple[str, str, str]],
    footer_note: str,
) -> dict[str, list[float]]:
    """Render a synthetic property document and return exact normalized bboxes per field_key."""
    is_cnic = doc_type == "cnic"
    w, h = (900, 560) if is_cnic else (900, 1220)
    bg_color = (246, 250, 247) if is_cnic else (252, 251, 246)
    img = Image.new("RGB", (w, h), bg_color)
    draw = ImageDraw.Draw(img)

    green = (11, 110, 79)
    dark = (20, 32, 27)
    muted = (79, 93, 87)
    border = (195, 208, 200)
    tint = (232, 244, 238)

    f_title = _load_font(28 if not is_cnic else 24, bold=True)
    f_sub = _load_font(16, bold=False)
    f_label = _load_font(18, bold=True)
    f_val = _load_font(20, bold=False)
    f_small = _load_font(14, bold=False)
    f_badge = _load_font(15, bold=True)

    # Outer border
    draw.rectangle([24, 24, w - 24, h - 24], outline=green, width=3)

    # Header band
    header_h = 110 if not is_cnic else 90
    draw.rectangle([24, 24, w - 24, 24 + header_h], fill=green)
    draw.text((48, 44), header_title, fill=(255, 255, 255), font=f_title)
    draw.text((48, 82 if not is_cnic else 76), subtitle, fill=(221, 241, 233), font=f_sub)

    # Prominent top-right SAMPLE badge
    draw.rounded_rectangle([w - 210, 42, w - 44, 78], radius=8, fill=(250, 204, 21))
    draw.text((w - 190, 50), "SAMPLE DATA", fill=(20, 32, 27), font=f_badge)

    # Generic placeholder emblem (strictly non-official geometric icon)
    if is_cnic:
        draw.rectangle([50, 145, 230, 365], fill=(225, 235, 230), outline=border, width=2)
        draw.ellipse([105, 185, 175, 255], fill=(160, 180, 170))
        draw.pieslice([80, 265, 200, 365], 180, 360, fill=(160, 180, 170))
        draw.text((76, 375), "SAMPLE PHOTO", fill=muted, font=f_small)
        table_x0 = 260
        table_x1 = w - 48
        y = 148
        row_h = 66
    else:
        table_x0 = 48
        table_x1 = w - 48
        y = 165
        row_h = 84

    bboxes: dict[str, list[float]] = {}
    for idx, (field_key, label, value) in enumerate(rows):
        row_y0 = y + idx * row_h
        row_y1 = row_y0 + row_h - 10
        fill = tint if idx % 2 == 0 else (255, 255, 255)
        draw.rounded_rectangle([table_x0, row_y0, table_x1, row_y1], radius=8, fill=fill, outline=border, width=1)
        draw.text((table_x0 + 18, row_y0 + 10), label, fill=muted, font=f_label)
        val_y = row_y0 + (34 if is_cnic else 40)
        draw.text((table_x0 + 18, val_y), value, fill=dark, font=f_val)

        # Normalized [x0, y0, x1, y1] covering this field row cleanly
        bboxes[field_key] = [
            round(table_x0 / w, 4),
            round(row_y0 / h, 4),
            round(table_x1 / w, 4),
            round(row_y1 / h, 4),
        ]

    # Placeholder stamp box (generic shape, never an official seal)
    if not is_cnic:
        stamp_y = h - 190
        draw.rounded_rectangle([48, stamp_y, w - 48, h - 80], radius=10, fill=(245, 248, 246), outline=border, width=1)
        draw.ellipse([w - 195, stamp_y + 12, w - 105, stamp_y + 98], outline=green, width=2)
        draw.text((w - 178, stamp_y + 46), "SAMPLE", fill=green, font=f_small)
        draw.text((66, stamp_y + 20), "Verification & Attestation Note (Synthetic)", fill=dark, font=f_label)
        draw.text((66, stamp_y + 52), footer_note, fill=muted, font=f_small)
    else:
        draw.text((260, h - 60), footer_note, fill=muted, font=f_small)

    draw.text(
        (48, h - 52),
        "Zameen-Guard Synthetic Test Fixture · Not a Government Document",
        fill=muted,
        font=f_small,
    )

    img = _draw_sample_watermark(img)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return bboxes


SAMPLE_CASES_SPEC: dict[str, dict[str, Any]] = {
    "double_sale": {
        "case_id": "case-sample-double-sale",
        "title": "Lahore · Mauza Kahna Nau (Double Sale Sample)",
        "title_ur": "لاہور · موضع کاہنہ نو (دوہری فروخت نمونہ)",
        "plot": {
            "district": "Lahore",
            "mauza": "Mauza Kahna Nau",
            "khewat": "142",
            "khasra": "1187/2",
        },
        "expected_verdict": "do_not_pay",
        "documents": [
            {
                "doc_id": "doc-ds-fard",
                "type": "fard",
                "filename": "fard_double_sale.png",
                "header": "FARD MALKIYAT (SAMPLE)",
                "subtitle": "Synthetic Land Ownership Extract · Mauza Kahna Nau, Lahore",
                "footer": "Mutation INT-2024-7741 recorded as contested in simulated registry.",
                "fields": [
                    ("owner_name", "Recorded Seller / Owner Name", "Haji Saeed Ahmad", 0.94),
                    ("father_name", "Father / Husband Name", "Muhammad Ismail", 0.92),
                    ("district", "District", "Lahore", 0.98),
                    ("mauza", "Mauza / Estate", "Mauza Kahna Nau", 0.96),
                    ("khewat", "Khewat Number", "142", 0.95),
                    ("khasra", "Khasra Number", "1187/2", 0.93),
                    ("area", "Total Area (Kanal / Marla)", "10 marla", 0.68),
                    ("mutation_no", "Latest Mutation (Intiqal) No.", "INT-2024-7741", 0.91),
                    ("issue_date", "Fard Issue Date", "2024-02-28", 0.95),
                ],
            },
            {
                "doc_id": "doc-ds-registry",
                "type": "registry",
                "filename": "registry_double_sale.png",
                "header": "REGISTERED SALE DEED / REGISTRY (SAMPLE)",
                "subtitle": "Synthetic Transfer Instrument · Sub-Registrar Lahore",
                "footer": "Proposed transfer deed presented prior to bayana payment.",
                "fields": [
                    ("registry_no", "Registry / Document No.", "REG-2024-8821", 0.96),
                    ("registry_date", "Execution Date", "2024-03-04", 0.95),
                    ("seller_name", "Seller (Vendor)", "Haji Saeed Ahmad", 0.93),
                    ("buyer_name", "Buyer (Vendee)", "Ayesha Siddiqui", 0.95),
                    ("khasra", "Property Khasra No.", "1187/2", 0.94),
                    ("area", "Transferred Area", "10 marla", 0.89),
                    ("sale_price", "Stated Consideration (PKR)", "8,500,000 PKR", 0.91),
                ],
            },
            {
                "doc_id": "doc-ds-cnic",
                "type": "cnic",
                "filename": "cnic_double_sale.png",
                "header": "IDENTITY CARD COPY (SAMPLE)",
                "subtitle": "Fictional Seller ID · Not a Real CNIC",
                "footer": "CNIC hashed with SHA-256 for cross-case checks.",
                "fields": [
                    ("full_name", "Full Name", "Haji Saeed Ahmad", 0.95),
                    ("father_name", "Father Name", "Muhammad Ismail", 0.93),
                    ("cnic_number", "Identity Number (Fictional)", "35202-0000142-3", 0.89),
                    ("date_of_birth", "Date of Birth", "1968-04-15", 0.92),
                    ("expiry_date", "Card Expiry Date", "2029-08-20", 0.94),
                ],
            },
        ],
    },
    "dead_seller": {
        "case_id": "case-sample-dead-seller",
        "title": "Rawalpindi · Mauza Chaklala (Sale After Death Sample)",
        "title_ur": "راولپنڈی · موضع چکلالہ (وفات کے بعد فروخت نمونہ)",
        "plot": {
            "district": "Rawalpindi",
            "mauza": "Mauza Chaklala",
            "khewat": "88",
            "khasra": "654/3",
        },
        "expected_verdict": "do_not_pay",
        "documents": [
            {
                "doc_id": "doc-dead-fard",
                "type": "fard",
                "filename": "fard_dead_seller.png",
                "header": "FARD MALKIYAT (SAMPLE)",
                "subtitle": "Synthetic Land Ownership Extract · Mauza Chaklala, Rawalpindi",
                "footer": "Simulated record notes owner deceased on 2021-05-03 without Intiqal-e-Wirasat.",
                "fields": [
                    ("owner_name", "Recorded Owner Name", "Bashir Ahmad", 0.95),
                    ("father_name", "Father Name", "Ghulam Nabi", 0.94),
                    ("district", "District", "Rawalpindi", 0.98),
                    ("mauza", "Mauza / Estate", "Mauza Chaklala", 0.96),
                    ("khewat", "Khewat Number", "88", 0.97),
                    ("khasra", "Khasra Number", "654/3", 0.96),
                    ("area", "Total Area (Kanal / Marla)", "1 kanal", 0.93),
                    ("mutation_no", "Latest Mutation (Intiqal) No.", "INT-2011-0501", 0.92),
                    ("issue_date", "Fard Issue Date", "2024-01-15", 0.74),
                ],
            },
            {
                "doc_id": "doc-dead-registry",
                "type": "registry",
                "filename": "registry_dead_seller.png",
                "header": "REGISTERED SALE DEED / REGISTRY (SAMPLE)",
                "subtitle": "Synthetic Transfer Instrument · Sub-Registrar Rawalpindi",
                "footer": "Execution date post-dates owner's recorded death date (2021-05-03).",
                "fields": [
                    ("registry_no", "Registry / Document No.", "REG-2024-1109", 0.95),
                    ("registry_date", "Execution Date", "2024-01-20", 0.94),
                    ("seller_name", "Seller (Vendor)", "Bashir Ahmad", 0.96),
                    ("buyer_name", "Buyer (Vendee)", "Imran Malik", 0.94),
                    ("khasra", "Property Khasra No.", "654/3", 0.95),
                    ("area", "Transferred Area", "1 kanal", 0.93),
                    ("sale_price", "Stated Consideration (PKR)", "24,000,000 PKR", 0.90),
                ],
            },
            {
                "doc_id": "doc-dead-cnic",
                "type": "cnic",
                "filename": "cnic_dead_seller.png",
                "header": "IDENTITY CARD COPY (SAMPLE)",
                "subtitle": "Fictional Seller ID · Not a Real CNIC",
                "footer": "Presented photocopy; verify original live status via NADRA.",
                "fields": [
                    ("full_name", "Full Name", "Bashir Ahmad", 0.94),
                    ("father_name", "Father Name", "Ghulam Nabi", 0.92),
                    ("cnic_number", "Identity Number (Fictional)", "37405-0000881-9", 0.72),
                    ("date_of_birth", "Date of Birth", "1948-11-02", 0.91),
                    ("expiry_date", "Card Expiry Date", "2026-10-01", 0.90),
                ],
            },
        ],
    },
    "clean": {
        "case_id": "case-sample-clean",
        "title": "Lahore · Chak Shahzad (Clean Transfer Sample)",
        "title_ur": "لاہور · چک شہزاد (صاف انتقال نمونہ)",
        "plot": {
            "district": "Lahore",
            "mauza": "Chak Shahzad",
            "khewat": "104",
            "khasra": "412/1",
        },
        "expected_verdict": "proceed",
        "documents": [
            {
                "doc_id": "doc-clean-fard",
                "type": "fard",
                "filename": "fard_clean.png",
                "header": "FARD MALKIYAT (SAMPLE)",
                "subtitle": "Synthetic Land Ownership Extract · Chak Shahzad, Lahore",
                "footer": "All fields match simulated registry record with continuous chain.",
                "fields": [
                    ("owner_name", "Recorded Owner Name", "Tariq Mahmood", 0.97),
                    ("father_name", "Father Name", "Abdul Rasheed", 0.95),
                    ("district", "District", "Lahore", 0.99),
                    ("mauza", "Mauza / Estate", "Chak Shahzad", 0.98),
                    ("khewat", "Khewat Number", "104", 0.98),
                    ("khasra", "Khasra Number", "412/1", 0.97),
                    ("area", "Total Area (Kanal / Marla)", "10 marla", 0.96),
                    ("mutation_no", "Latest Mutation (Intiqal) No.", "INT-2019-3104", 0.95),
                    ("issue_date", "Fard Issue Date", "2024-11-10", 0.97),
                ],
            },
            {
                "doc_id": "doc-clean-registry",
                "type": "registry",
                "filename": "registry_clean.png",
                "header": "REGISTERED SALE DEED / REGISTRY (SAMPLE)",
                "subtitle": "Synthetic Transfer Instrument · Sub-Registrar Lahore",
                "footer": "Consistent ownership, area, and dates across all documents.",
                "fields": [
                    ("registry_no", "Registry / Document No.", "REG-2024-5520", 0.97),
                    ("registry_date", "Execution Date", "2024-11-14", 0.96),
                    ("seller_name", "Seller (Vendor)", "Tariq Mahmood", 0.97),
                    ("buyer_name", "Buyer (Vendee)", "Sanaullah Khan", 0.96),
                    ("khasra", "Property Khasra No.", "412/1", 0.97),
                    ("area", "Transferred Area", "10 marla", 0.95),
                    ("sale_price", "Stated Consideration (PKR)", "12,500,000 PKR", 0.94),
                ],
            },
            {
                "doc_id": "doc-clean-cnic",
                "type": "cnic",
                "filename": "cnic_clean.png",
                "header": "IDENTITY CARD COPY (SAMPLE)",
                "subtitle": "Fictional Seller ID · Not a Real CNIC",
                "footer": "Valid 5-7-1 fictional identity format.",
                "fields": [
                    ("full_name", "Full Name", "Tariq Mahmood", 0.98),
                    ("father_name", "Father Name", "Abdul Rasheed", 0.96),
                    ("cnic_number", "Identity Number (Fictional)", "35201-0000104-1", 0.97),
                    ("date_of_birth", "Date of Birth", "1976-02-19", 0.96),
                    ("expiry_date", "Card Expiry Date", "2031-05-11", 0.96),
                ],
            },
        ],
    },
}


def ensure_sample_files() -> dict[str, dict[str, Any]]:
    """Generate synthetic document PNGs and truth.json for all 3 canonical cases."""
    truths: dict[str, dict[str, Any]] = {}
    for slug, spec in SAMPLE_CASES_SPEC.items():
        case_dir = CASES_DATA_DIR / slug
        case_dir.mkdir(parents=True, exist_ok=True)
        truth_docs: list[dict[str, Any]] = []

        for doc_spec in spec["documents"]:
            img_path = case_dir / doc_spec["filename"]
            rows = [(k, lbl, val) for (k, lbl, val, _conf) in doc_spec["fields"]]
            bboxes = _render_document_image(
                out_path=img_path,
                doc_type=doc_spec["type"],
                header_title=doc_spec["header"],
                subtitle=doc_spec["subtitle"],
                rows=rows,
                footer_note=doc_spec["footer"],
            )
            extracted: dict[str, Any] = {}
            for k, _lbl, val, conf in doc_spec["fields"]:
                extracted[k] = {
                    "value": val,
                    "confidence": conf,
                    "page": 1,
                    "bbox": bboxes.get(k),
                }
            truth_docs.append(
                {
                    "doc_id": doc_spec["doc_id"],
                    "type": doc_spec["type"],
                    "filename": doc_spec["filename"],
                    "image_path": str(img_path),
                    "extracted": extracted,
                }
            )

        truth_payload = {
            "slug": slug,
            "case_id": spec["case_id"],
            "title": spec["title"],
            "title_ur": spec["title_ur"],
            "plot": spec["plot"],
            "expected_verdict": spec["expected_verdict"],
            "documents": truth_docs,
        }
        (case_dir / "truth.json").write_text(
            json.dumps(truth_payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        truths[slug] = truth_payload
    return truths


if __name__ == "__main__":
    generated = ensure_sample_files()
    print(f"Generated {len(generated)} synthetic cases in {CASES_DATA_DIR}")
