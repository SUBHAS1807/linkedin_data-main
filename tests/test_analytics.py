"""
Unit tests for the analytics summary report generator.
"""

import os
import pytest

from src.analytics import generate_summary_report


SAMPLE_PROFILES = [
    {
        "name": "Amit Kumar",
        "headline": "Software Engineer at TCS",
        "employment_status": "Employed",
        "current_company": "TCS",
        "field_of_study": "Computer Science and Engineering",
        "graduation_year": "2020",
        "city": "Kolkata",
        "state": "West Bengal",
        "country": "India",
        "location": "Kolkata, West Bengal, India",
    },
    {
        "name": "Priya Sen",
        "headline": "Open to work",
        "employment_status": "Seeking Opportunities",
        "current_company": "",
        "field_of_study": "Information Technology",
        "graduation_year": "2025",
        "city": "Bangalore",
        "state": "Karnataka",
        "country": "India",
        "location": "Bangalore, India",
    },
]


def test_generate_summary_report(tmp_path):
    report_path = str(tmp_path / "summary_test.md")
    result_path = generate_summary_report(SAMPLE_PROFILES, output_path=report_path)

    assert os.path.exists(result_path)

    with open(result_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "KGEC LinkedIn Alumni Analytics Report" in content
    assert "**Total Alumni Profiles Extracted:** 2" in content
    assert "Employed" in content
    assert "Seeking Opportunities" in content
    assert "TCS" in content
    assert "Computer Science and Engineering" in content
    assert "Kolkata" in content


def test_generate_summary_report_empty():
    with pytest.raises(ValueError, match="Cannot generate summary report"):
        generate_summary_report([])
