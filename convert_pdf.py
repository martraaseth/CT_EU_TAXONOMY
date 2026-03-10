"""Convert PDF to Markdown."""
import sys
import os
import fitz
import re

PDF_PATH = "KLPs årsrapport 2024 EU Taksonomien.pdf"
MD_PATH = "KLPs årsrapport 2024 EU Taksonomien.md"

# Font size thresholds for heading detection
H1_SIZE = 20.0
H2_SIZE = 14.0
H3_SIZE = 12.0


def is_bold(span):
    font = span["font"]
    return "Bold" in font or "SemiBold" in font or "Black" in font


def detect_heading_level(span):
    size = span["size"]
    if size >= H1_SIZE:
        return 1
    if size >= H2_SIZE:
        return 2
    if size >= H3_SIZE and is_bold(span):
        return 3
    return 0


def format_table(table):
    """Convert a PyMuPDF table to Markdown table format."""
    data = table.extract()
    if not data or len(data) < 1:
        return ""

    # Clean cells
    cleaned = []
    for row in data:
        cleaned_row = []
        for cell in row:
            if cell is None:
                cleaned_row.append("")
            else:
                # Clean whitespace, newlines
                text = str(cell).replace("\n", " ").strip()
                # Escape pipes
                text = text.replace("|", "\\|")
                cleaned_row.append(text)
        cleaned.append(cleaned_row)

    if not cleaned:
        return ""

    # Build markdown table
    lines = []
    # Header row
    lines.append("| " + " | ".join(cleaned[0]) + " |")
    # Separator
    lines.append("| " + " | ".join(["---"] * len(cleaned[0])) + " |")
    # Data rows
    for row in cleaned[1:]:
        # Pad row if needed
        while len(row) < len(cleaned[0]):
            row.append("")
        lines.append("| " + " | ".join(row[: len(cleaned[0])]) + " |")

    return "\n".join(lines)


def get_table_areas(page):
    """Get bounding boxes of all tables on a page."""
    tables = page.find_tables()
    areas = []
    for t in tables.tables:
        areas.append(fitz.Rect(t.bbox))
    return areas, tables.tables


def text_in_table(block_rect, table_areas):
    """Check if a text block overlaps with any table area."""
    for area in table_areas:
        if block_rect.intersects(area):
            return True
    return False


def extract_page_text(page, table_areas):
    """Extract text blocks that aren't inside tables, with heading detection."""
    blocks = page.get_text("dict")["blocks"]
    md_parts = []

    for block in blocks:
        if block["type"] != 0:  # skip images
            continue

        block_rect = fitz.Rect(block["bbox"])
        if text_in_table(block_rect, table_areas):
            continue

        block_text_parts = []
        block_heading_level = 0

        for line in block["lines"]:
            line_text = ""
            line_heading = 0
            for span in line["spans"]:
                text = span["text"].strip()
                if not text:
                    continue
                level = detect_heading_level(span)
                if level > 0:
                    line_heading = max(line_heading, level)
                if is_bold(span) and level == 0:
                    line_text += f"**{text}** "
                else:
                    line_text += text + " "

            line_text = line_text.strip()
            if line_text:
                block_text_parts.append(line_text)
                block_heading_level = max(block_heading_level, line_heading)

        if not block_text_parts:
            continue

        combined = " ".join(block_text_parts)

        if block_heading_level > 0:
            prefix = "#" * block_heading_level
            # Remove bold markers from headings
            combined = combined.replace("**", "")
            md_parts.append(f"\n{prefix} {combined}\n")
        else:
            md_parts.append(combined)

    return "\n\n".join(md_parts)


def convert(pdf_path=PDF_PATH, md_path=MD_PATH):
    doc = fitz.open(pdf_path)
    md_lines = []

    for i in range(len(doc)):
        page = doc[i]
        md_lines.append(f"\n<!-- Page {i + 1} -->\n")

        # Get table areas and table objects
        table_areas, table_objects = get_table_areas(page)

        # Extract non-table text
        text = extract_page_text(page, table_areas)
        if text.strip():
            md_lines.append(text)

        # Add tables
        for table in table_objects:
            md_table = format_table(table)
            if md_table.strip():
                md_lines.append("\n" + md_table + "\n")

    page_count = len(doc)
    doc.close()

    output = "\n".join(md_lines)
    # Clean up excessive blank lines
    output = re.sub(r"\n{4,}", "\n\n\n", output)

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(output)

    print(f"Done: {md_path}")
    print(f"Pages processed: {page_count}")


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        input_pdf = sys.argv[1]
        if len(sys.argv) >= 3:
            output_md = sys.argv[2]
        else:
            output_md = os.path.splitext(input_pdf)[0] + ".md"
        convert(input_pdf, output_md)
    else:
        convert()
