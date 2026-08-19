"""
Analytics and Summary Report Generator for KGEC LinkedIn Alumni Data.

Generates a formatted Markdown report with statistics on employment status,
top employers, branch distribution, year trends, and geographic hubs.
"""

from collections import Counter
from datetime import datetime
import os
from typing import Optional


def generate_summary_report(
    profiles: list[dict],
    output_path: Optional[str] = None,
    output_dir: str = "output",
) -> str:
    """
    Generate a Markdown summary report analyzing alumni dataset.

    Returns:
        Absolute path to the created markdown file.
    """
    if not profiles:
        raise ValueError("Cannot generate summary report from empty profiles list.")

    os.makedirs(output_dir, exist_ok=True)
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(output_dir, f"kgec_alumni_summary_{timestamp}.md")

    total_profiles = len(profiles)

    # 1. Employment Status Breakdown
    statuses = Counter(p.get("employment_status", "Unknown") for p in profiles)

    # 2. Top Employers
    companies = Counter(
        p.get("current_company", "").strip()
        for p in profiles
        if p.get("current_company", "").strip()
    )

    # 3. Graduation Years
    years = Counter(
        p.get("graduation_year", "").strip()
        for p in profiles
        if p.get("graduation_year", "").strip()
    )

    # 4. Fields of Study
    fields = Counter(
        p.get("field_of_study", "").strip()
        for p in profiles
        if p.get("field_of_study", "").strip()
    )

    # 5. Cities / Locations
    cities = Counter(
        p.get("city", "").strip() or p.get("location", "").strip()
        for p in profiles
        if (p.get("city", "").strip() or p.get("location", "").strip())
    )

    lines = []
    lines.append("# KGEC LinkedIn Alumni Analytics Report")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Total Alumni Profiles Extracted:** {total_profiles}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # ── Section 1: Employment Status Breakdown ────────────────────────────
    lines.append("## 1. Employment & Career Status Breakdown")
    lines.append("")
    lines.append("| Status | Count | Percentage |")
    lines.append("|---|---|---|")
    for status, count in statuses.most_common():
        pct = (count / total_profiles) * 100
        lines.append(f"| **{status}** | {count} | {pct:.1f}% |")
    lines.append("")

    # ── Section 2: Top Employers ──────────────────────────────────────────
    lines.append("## 2. Top Employers")
    lines.append("")
    if companies:
        lines.append("| Employer / Company | Alumni Count |")
        lines.append("|---|---|")
        for comp, count in companies.most_common(10):
            lines.append(f"| {comp} | {count} |")
    else:
        lines.append("No explicit current company data available.")
    lines.append("")

    # ── Section 3: Field of Study / Branch Distribution ───────────────────
    lines.append("## 3. Department / Field of Study Distribution")
    lines.append("")
    if fields:
        lines.append("| Department / Branch | Alumni Count | Percentage |")
        lines.append("|---|---|---|")
        for fld, count in fields.most_common():
            pct = (count / total_profiles) * 100
            lines.append(f"| {fld} | {count} | {pct:.1f}% |")
    else:
        lines.append("No department information extracted.")
    lines.append("")

    # ── Section 4: Graduation Year Trend ─────────────────────────────────
    lines.append("## 4. Graduation Year Breakdown")
    lines.append("")
    if years:
        lines.append("| Graduation Year | Alumni Count |")
        lines.append("|---|---|")
        for yr in sorted(years.keys(), reverse=True):
            lines.append(f"| {yr} | {years[yr]} |")
    else:
        lines.append("No graduation year data extracted.")
    lines.append("")

    # ── Section 5: Top Geographic Hubs ────────────────────────────────────
    lines.append("## 5. Top Geographic Locations")
    lines.append("")
    if cities:
        lines.append("| City / Region | Alumni Count |")
        lines.append("|---|---|")
        for city, count in cities.most_common(10):
            lines.append(f"| {city} | {count} |")
    else:
        lines.append("No geographic location data extracted.")
    lines.append("")

    content = "\n".join(lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    return os.path.abspath(output_path)
