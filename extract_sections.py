"""Extract relevant regulation sections for the EU Taxonomy audit."""
import re

EU_DIR = "eu_doc_files"
OUTPUT = "docs/regulation-extracts.md"


def read_file(filename):
    with open(f"{EU_DIR}/{filename}", "r", encoding="utf-8") as f:
        return f.readlines()


def extract_article_range(lines, start_art, end_art):
    """Extract lines from 'Article {start_art}' up to 'Article {end_art}'."""
    collecting = False
    result = []
    for line in lines:
        stripped = line.strip()
        if re.match(rf"^Article {start_art}\b", stripped):
            collecting = True
        if collecting and re.match(rf"^Article {end_art}\b", stripped):
            break
        if collecting:
            result.append(line)
    return result


def extract_single_article(lines, art_num, next_art_num=None):
    """Extract a single article. If next_art_num is None, uses art_num+1."""
    if next_art_num is None:
        next_art_num = art_num + 1
    return extract_article_range(lines, art_num, next_art_num)


def extract_by_pattern(lines, start_pattern, end_pattern):
    """Extract lines between two regex patterns."""
    collecting = False
    result = []
    for line in lines:
        stripped = line.strip()
        if not collecting and re.search(start_pattern, stripped):
            collecting = True
        if collecting:
            if result and re.search(end_pattern, stripped):
                break
            result.append(line)
    return result


def extract_from_line(lines, start_pattern, max_lines=200):
    """Extract max_lines starting from first match of pattern."""
    for i, line in enumerate(lines):
        if re.search(start_pattern, line.strip()):
            return lines[i : i + max_lines]
    return []


def lines_to_text(lines):
    text = "".join(lines).strip()
    # Remove repeated page headers/footers from EU official journal
    text = re.sub(r"\n+## (EN\s+)?OJ C.*?\n", "\n", text)
    text = re.sub(r"\n+ELI:.*?\n", "\n", text)
    text = re.sub(r"\n+\d+/\d+\s+ELI:.*?\n", "\n", text)
    text = re.sub(r"\n+EN Official Journal.*?\n", "\n", text)
    text = re.sub(r"\n+L \d+/\d+\s+EN.*?\n", "\n", text)
    # Clean up excessive blank lines
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text


def main():
    output_parts = []

    def add_section(title, text):
        output_parts.append(f"\n## {title}\n\n{text}\n")

    # =========================================================================
    # EU 2020/852 - Taxonomy Regulation
    # =========================================================================
    output_parts.append("# EU Regulation Extracts for Taxonomy Audit\n")
    output_parts.append(
        "This file contains only the articles and sections referenced "
        "in `docs/revision-plan.md`.\n"
    )
    output_parts.append("---\n")
    output_parts.append("\n# EU 2020/852 — Taxonomy Regulation\n")

    r852 = read_file("CELEX_32020R0852_EN_TXT.md")

    for art in [3, 8, 9, 10, 11, 16, 17, 18]:
        next_art = art + 1
        lines = extract_single_article(r852, art, next_art)
        if lines:
            add_section(f"EU 2020/852 — Article {art}", lines_to_text(lines))

    # =========================================================================
    # EU 2021/2139 - Climate Delegated Act
    # =========================================================================
    output_parts.append("\n---\n")
    output_parts.append("\n# EU 2021/2139 — Climate Delegated Act\n")

    r2139 = read_file("CELEX_32021R2139_EN_TXT.md")

    # Activities 7.1, 7.2, 7.3, 7.5, 7.7 from Annex I
    activity_sections = [
        ("7.1", "Construction of new buildings", r"^7\.1\.\s+\*\*Construction", r"^7\.2\.\s+\*\*"),
        ("7.2", "Renovation of existing buildings", r"^7\.2\.\s+\*\*Renovation", r"^7\.3\.\s+\*\*"),
        ("7.3", "Energy efficiency equipment", r"^7\.3\.\s+\*\*Installation.*energy efficiency", r"^7\.4\.\s+\*\*"),
        ("7.5", "Energy measurement instruments", r"^7\.5\.\s+\*\*Installation.*measuring", r"^7\.6\.\s+\*\*"),
        ("7.7", "Acquisition and ownership of buildings", r"^7\.7\.\s+\*\*Acquisition", r"^7\.8\.|^8\.\s|^<!-- Page"),
    ]

    # Find the first occurrence of each section in Annex I (not Annex II)
    for act_num, act_name, start_pat, end_pat in activity_sections:
        lines = extract_by_pattern(r2139, start_pat, end_pat)
        if lines:
            add_section(
                f"EU 2021/2139 — Annex I, Section {act_num}: {act_name}",
                lines_to_text(lines),
            )

    # Activity 10.1 Non-life insurance
    lines_10_1 = extract_by_pattern(
        r2139,
        r"^10\.1\.\s+\*\*Non-life insurance",
        r"^10\.2\.\s+\*\*|^<!-- Page",
    )
    if lines_10_1:
        add_section(
            "EU 2021/2139 — Annex II, Section 10.1: Non-life insurance",
            lines_to_text(lines_10_1),
        )

    # Appendix A - DNSH climate risk classification
    lines_app_a = extract_by_pattern(
        r2139,
        r"Appendix A\s*(Generic criteria|$)",
        r"^Appendix B|^ANNEX II|^<!-- Page \d+ -->$",
    )
    # Appendix A can be short, so grab more context
    if not lines_app_a or len(lines_app_a) < 5:
        lines_app_a = extract_from_line(r2139, r"Appendix A", max_lines=150)
    if lines_app_a:
        add_section(
            "EU 2021/2139 — Appendix A: Generic DNSH criteria for climate change adaptation",
            lines_to_text(lines_app_a),
        )

    # =========================================================================
    # EU 2021/2178 - Disclosure Regulation
    # =========================================================================
    output_parts.append("\n---\n")
    output_parts.append("\n# EU 2021/2178 — Disclosure Delegated Regulation\n")

    r2178 = read_file("CELEX_32021R2178_EN_TXT.md")

    for art in [1, 2, 3, 4, 5, 6, 7, 8]:
        next_art = art + 1
        lines = extract_single_article(r2178, art, next_art)
        if lines:
            add_section(f"EU 2021/2178 — Article {art}", lines_to_text(lines))

    # =========================================================================
    # EU 2022/1214 - Complementary Climate Delegated Act (Nuclear/Gas)
    # =========================================================================
    output_parts.append("\n---\n")
    output_parts.append(
        "\n# EU 2022/1214 — Complementary Climate Delegated Act (Nuclear/Gas)\n"
    )

    r1214 = read_file("CELEX_32022R1214_EN_TXT.md")

    # Articles 1-2 (Art 3 is just entry into force)
    for art in [1, 2]:
        lines = extract_single_article(r1214, art, art + 1)
        if lines:
            add_section(f"EU 2022/1214 — Article {art}", lines_to_text(lines))

    # Activity definitions 4.26-4.31
    for section_num, title_pat, end_pat in [
        ("4.26", r"4\.26\.\s+\*\*Pre-commercial", r"4\.27\.\s+\*\*"),
        ("4.27", r"4\.27\.\s+\*\*Construction.*nuclear", r"4\.28\.\s+\*\*"),
        ("4.28", r"4\.28\.\s+\*\*Electricity.*nuclear", r"4\.29\.\s+\*\*"),
        ("4.29", r"4\.29\.\s+\*\*Electricity.*fossil", r"4\.30\.\s+\*\*"),
        ("4.30", r"4\.30\.\s+\*\*High-efficiency", r"4\.31\.\s+\*\*"),
        ("4.31", r"4\.31\.\s+\*\*Production.*heat", r"^In Annex II|^<!-- Page"),
    ]:
        lines = extract_by_pattern(r1214, title_pat, end_pat)
        if lines:
            add_section(
                f"EU 2022/1214 — Annex I, Section {section_num}",
                lines_to_text(lines),
            )

    # =========================================================================
    # Commission Notice 2024/6691
    # =========================================================================
    output_parts.append("\n---\n")
    output_parts.append(
        "\n# Commission Notice 2024/6691 — Mixed-Group Methodology\n"
    )

    r6691 = read_file("OJ_C_202406691_EN_TXT.md")

    # Q7: Financial conglomerates — KPI consolidation methodology
    lines_q7 = extract_by_pattern(
        r6691,
        r"^7\.\s+\*\*Which KPIs",
        r"^8\.\s+\*\*How",
    )
    if lines_q7:
        add_section(
            "Commission Notice 2024/6691 — Q7: Financial conglomerate KPI consolidation",
            lines_to_text(lines_q7),
        )

    # Q9: Mixed financial/non-financial groups
    lines_q9 = extract_by_pattern(
        r6691,
        r"^9\.\s+\*\*What KPIs.*different types.*non-financial",
        r"^10\.\s+\*\*How",
    )
    if lines_q9:
        add_section(
            "Commission Notice 2024/6691 — Q9: Mixed group (financial + non-financial subsidiaries)",
            lines_to_text(lines_q9),
        )

    # Appendix II — just the tables and formula
    lines_app2 = extract_from_line(r6691, r"^Appendix II", max_lines=60)
    if lines_app2:
        # Filter out page header noise
        filtered = [
            l for l in lines_app2
            if not re.match(r"^##\s+(EN\s+)?OJ C", l.strip())
            and not re.match(r"^ELI:", l.strip())
            and not re.match(r"^\d+/\d+\s+ELI:", l.strip())
        ]
        add_section(
            "Commission Notice 2024/6691 — Appendix II (Numerical example)",
            lines_to_text(filtered),
        )

    # =========================================================================
    # Directive 2013/34/EU
    # =========================================================================
    output_parts.append("\n---\n")
    output_parts.append(
        "\n# Directive 2013/34/EU — Accounting Directive\n"
    )

    r2013 = read_file("CELEX_32013L0034_EN_TXT.md")

    # Art 19 and 29 (the original articles; 19a/29a were added by CSRD)
    lines_19 = extract_single_article(r2013, 19, 20)
    if lines_19:
        add_section(
            "Directive 2013/34/EU — Article 19 (Management report)",
            lines_to_text(lines_19),
        )

    lines_29 = extract_single_article(r2013, 29, 30)
    if lines_29:
        add_section(
            "Directive 2013/34/EU — Article 29 (Consolidated management report)",
            lines_to_text(lines_29),
        )

    # Note about 19a/29a
    output_parts.append(
        "\n> **Note:** Articles 19a and 29a were introduced by the CSRD "
        "(Directive 2022/2464) amending Directive 2013/34/EU. This PDF contains "
        "the original 2013 text without CSRD amendments. The key concept: "
        "Art. 19a requires undertakings meeting size thresholds to include a "
        "non-financial/sustainability statement in their management report. "
        "Art. 29a extends this to consolidated reports. These articles define "
        "which undertakings are subject to taxonomy reporting obligations.\n"
    )

    # =========================================================================
    # Write output
    # =========================================================================
    output = "\n".join(output_parts)
    output = re.sub(r"\n{4,}", "\n\n\n", output)

    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write(output)

    print(f"Done: {OUTPUT}")
    print(f"Size: {len(output):,} characters")


if __name__ == "__main__":
    main()
