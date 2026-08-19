"""
Export parsed profile data to CSV and JSON files.
"""

import csv
import json
import os
from datetime import datetime
from typing import Optional

from src.config import CSV_FIELDS, DEFAULT_OUTPUT_DIR


def export_to_csv(
    profiles: list[dict],
    output_path: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> str:
    """
    Write a list of parsed profile dicts to a CSV file.

    Returns:
        Absolute path of the written CSV file.
    """
    if not profiles:
        raise ValueError("No profiles to export.")

    profiles = deduplicate(profiles)
    profiles = _sort_profiles(profiles)

    if output_path is None:
        out_dir = output_dir or DEFAULT_OUTPUT_DIR
        os.makedirs(out_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(out_dir, f"kgec_alumni_{timestamp}.csv")
    else:
        parent = os.path.dirname(output_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for profile in profiles:
            row = {field: profile.get(field, "") for field in CSV_FIELDS}
            writer.writerow(row)

    return os.path.abspath(output_path)


def export_to_json(
    profiles: list[dict],
    output_path: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> str:
    """
    Write a list of parsed profile dicts to a JSON file.

    Returns:
        Absolute path of the written JSON file.
    """
    if not profiles:
        raise ValueError("No profiles to export.")

    profiles = deduplicate(profiles)
    profiles = _sort_profiles(profiles)

    if output_path is None:
        out_dir = output_dir or DEFAULT_OUTPUT_DIR
        os.makedirs(out_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(out_dir, f"kgec_alumni_{timestamp}.json")
    else:
        parent = os.path.dirname(output_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(profiles, f, indent=2, ensure_ascii=False)

    return os.path.abspath(output_path)


def export_data(
    profiles: list[dict],
    fmt: str = "csv",
    output_path: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> list[str]:
    """
    Export profile data in requested format ("csv", "json", or "all").

    Returns:
        List of absolute file paths created.
    """
    fmt_lower = fmt.lower()
    exported_files = []

    if fmt_lower in ["csv", "all"]:
        csv_path = export_to_csv(profiles, output_path=output_path, output_dir=output_dir)
        exported_files.append(csv_path)

    if fmt_lower in ["json", "all"]:
        # If explicit output_path ended with .csv, change extension for json
        json_out = output_path
        if json_out and json_out.endswith(".csv"):
            json_out = json_out[:-4] + ".json"

        json_path = export_to_json(profiles, output_path=json_out, output_dir=output_dir)
        exported_files.append(json_path)

    if not exported_files:
        raise ValueError(f"Unsupported format: '{fmt}'. Choose 'csv', 'json', or 'all'.")

    return exported_files


def deduplicate(profiles: list[dict]) -> list[dict]:
    """Remove duplicate profiles based on linkedin_url."""
    seen: set[str] = set()
    unique: list[dict] = []

    for p in profiles:
        url = p.get("linkedin_url", "")
        if url and url not in seen:
            seen.add(url)
            unique.append(p)
        elif not url:
            unique.append(p)

    return unique


def _sort_profiles(profiles: list[dict]) -> list[dict]:
    """Sort profiles by graduation year (known years first), then by name."""
    return sorted(
        profiles,
        key=lambda p: (
            0 if p.get("graduation_year", "") else 1,
            p.get("graduation_year", "9999"),
            p.get("name", ""),
        ),
    )
