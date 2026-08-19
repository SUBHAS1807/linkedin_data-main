"""
Unit tests for the multi-format exporter (CSV & JSON).
"""

import csv
import json
import os
import pytest

from src.config import CSV_FIELDS
from src.exporter import deduplicate, export_data, export_to_csv, export_to_json


SAMPLE_PROFILES = [
    {
        "name": "Amit Kumar",
        "headline": "Software Engineer at TCS",
        "employment_status": "Employed",
        "current_company": "TCS",
        "degree": "Bachelor of Technology",
        "field_of_study": "Computer Science and Engineering",
        "graduation_year": "2020",
        "city": "Kolkata",
        "state": "West Bengal",
        "country": "India",
        "location": "Kolkata, India",
        "connections": "500+",
        "linkedin_url": "https://linkedin.com/in/amit-kumar-123",
        "about_snippet": "Experienced software engineer.",
    },
    {
        "name": "Priya Sen",
        "headline": "Data Analyst at Wipro",
        "employment_status": "Employed",
        "current_company": "Wipro",
        "degree": "Bachelor of Technology",
        "field_of_study": "Information Technology",
        "graduation_year": "2018",
        "city": "Bangalore",
        "state": "Karnataka",
        "country": "India",
        "location": "Bangalore, India",
        "connections": "300",
        "linkedin_url": "https://linkedin.com/in/priya-sen-456",
        "about_snippet": "Data analytics professional.",
    },
]


def test_export_to_csv(tmp_path):
    output_path = str(tmp_path / "test_output.csv")
    result_path = export_to_csv(SAMPLE_PROFILES, output_path=output_path)

    assert os.path.exists(result_path)

    with open(output_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        assert list(reader.fieldnames) == CSV_FIELDS
        rows = list(reader)
        assert len(rows) == 2


def test_export_to_json(tmp_path):
    output_path = str(tmp_path / "test_output.json")
    result_path = export_to_json(SAMPLE_PROFILES, output_path=output_path)

    assert os.path.exists(result_path)

    with open(output_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        assert len(data) == 2
        assert data[0]["name"] == "Priya Sen"  # Sorted by year (2018 < 2020)


def test_export_data_all(tmp_path):
    files = export_data(SAMPLE_PROFILES, fmt="all", output_dir=str(tmp_path))
    assert len(files) == 2
    assert any(f.endswith(".csv") for f in files)
    assert any(f.endswith(".json") for f in files)


def test_deduplicate():
    profiles = [
        {"name": "A", "linkedin_url": "https://linkedin.com/in/a"},
        {"name": "A copy", "linkedin_url": "https://linkedin.com/in/a"},
    ]
    result = deduplicate(profiles)
    assert len(result) == 1
    assert result[0]["name"] == "A"
