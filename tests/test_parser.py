"""
Unit tests for the profile parser.

Uses realistic search snippet data modelled on actual Firecrawl results
from LinkedIn search.
"""

import pytest

from src.parser import (
    filter_through_2026,
    is_valid_profile,
    parse_profile,
    _extract_name,
    _extract_headline,
    _extract_location,
    _extract_company,
    _extract_degree,
    _extract_field_of_study,
    _extract_graduation_year,
    _extract_connections,
)


# ── Realistic test fixtures ────────────────────────────────────────────────


RESULT_STUDENT = {
    "url": "https://in.linkedin.com/in/debojit-malakar-38b93b253",
    "title": "Debojit Malakar - Student at Kalyani Government Engineering College",
    "description": (
        "Student at Kalyani Government Engineering College · "
        "Education: Kalyani Government Engineering College · "
        "Location: 700060 · 156 connections on LinkedIn."
    ),
}

RESULT_BTECH_WITH_YEAR = {
    "url": "https://in.linkedin.com/in/ram-krishna-sarkar-8ab5b1201",
    "title": "Ram krishna sarkar - Student at Kalyani Government Engineering College",
    "description": (
        "Kalyani Government Engineering College Graphic. "
        "Kalyani Government Engineering College. "
        "Bachelor of Technology - BTech Information Technology. "
        "2020 - 2024."
    ),
}

RESULT_PROFESSIONAL = {
    "url": "https://in.linkedin.com/in/umar-hayat-khan-04ab67141",
    "title": "Umar Hayat Khan - Attended KALYANI GOVERNMENT ... - LinkedIn",
    "description": (
        "Kalyani Government Engineering College · Location: West Bengal. "
        "West Bengal, India 515 followers 500+ connections. "
        "Bachelor of Technology Computer Science 2013 - 2017."
    ),
}

RESULT_GRADUATING_2026 = {
    "url": "https://in.linkedin.com/in/priyanka-gorai-98694a253",
    "title": "Priyanka Gorai - Test technician@Micron technology - LinkedIn",
    "description": (
        "Pursuing a Bachelor of Technology in Electrical Engineering "
        "at Kalyani Government Engineering College, "
        "expected to graduate in July 2026."
    ),
}

RESULT_MECHANICAL = {
    "url": "https://sg.linkedin.com/in/subham-pal-5ba53a147",
    "title": "subham pal - Attended KALYANI GOVERNMENT ENGINEERING ... - LinkedIn",
    "description": (
        "KALYANI GOVERNMENT ENGINEERING. "
        "ERING COLLEGE 102 Bachelor of Technology "
        "Mechanical Engineering 2013 - 2017"
    ),
}

RESULT_CORPORATE_CELL = {
    "url": "https://in.linkedin.com/in/kgec-kalyani-corporate-relations-cell-943b18a3",
    "title": "KGEC, Kalyani- Corporate Relations Cell - _ - LinkedIn",
    "description": (
        "alumni have received prestigious awards from international "
        "organizations like Microsoft, Google etc."
    ),
}

RESULT_WITH_COMPANY = {
    "url": "https://in.linkedin.com/in/jane-doe-12345",
    "title": "Jane Doe - Software Engineer at Google - LinkedIn",
    "description": (
        "Experience: Google · Location: Bangalore, India · "
        "Bachelor of Technology - BTech Computer Science and Engineering. "
        "2018 - 2022. 500+ connections on LinkedIn."
    ),
}


# ── Name extraction ────────────────────────────────────────────────────────


class TestExtractName:
    def test_standard_title(self):
        assert _extract_name("Debojit Malakar - Student at KGEC") == "Debojit Malakar"

    def test_title_with_linkedin_suffix(self):
        assert _extract_name("Umar Hayat Khan - Attended KGEC - LinkedIn") == "Umar Hayat Khan"

    def test_name_only(self):
        assert _extract_name("John Smith") == "John Smith"

    def test_empty(self):
        assert _extract_name("") == ""

    def test_trailing_dots(self):
        assert _extract_name("Ram krishna sarkar - Student...") == "Ram krishna sarkar"


# ── Headline extraction ───────────────────────────────────────────────────


class TestExtractHeadline:
    def test_standard_headline(self):
        assert _extract_headline(
            "Debojit Malakar - Student at Kalyani Government Engineering College"
        ) == "Student at Kalyani Government Engineering College"

    def test_with_linkedin_suffix(self):
        assert _extract_headline(
            "Umar Hayat Khan - Attended KGEC - LinkedIn"
        ) == "Attended KGEC"

    def test_no_headline(self):
        assert _extract_headline("John Smith") == ""

    def test_empty(self):
        assert _extract_headline("") == ""

    def test_headline_with_at_company(self):
        assert _extract_headline(
            "Jane Doe - Software Engineer at Google - LinkedIn"
        ) == "Software Engineer at Google"


# ── Location extraction ───────────────────────────────────────────────────


class TestExtractLocation:
    def test_explicit_location(self):
        desc = "Location: West Bengal. West Bengal, India 515 followers"
        assert "West Bengal" in _extract_location(desc)

    def test_location_with_connections(self):
        desc = "Location: 700060 · 156 connections on LinkedIn."
        assert _extract_location(desc) == "700060"

    def test_city_state_india(self):
        desc = "Experience: Google · Location: Bangalore, India · BTech"
        assert "Bangalore" in _extract_location(desc)

    def test_no_location(self):
        assert _extract_location("Just some random text.") == ""

    def test_empty(self):
        assert _extract_location("") == ""


# ── Company extraction ────────────────────────────────────────────────────


class TestExtractCompany:
    def test_from_experience(self):
        desc = "Experience: Google · Location: Bangalore"
        assert _extract_company(desc, "") == "Google"

    def test_from_headline(self):
        title = "Jane Doe - Software Engineer at Google - LinkedIn"
        assert _extract_company("", title) == "Google"

    def test_skips_college_as_company(self):
        desc = "Experience: Kalyani Government Engineering College · Location: Kalyani"
        assert _extract_company(desc, "") == ""

    def test_no_company(self):
        assert _extract_company("Just a student description.", "John - Student") == ""


# ── Degree extraction ─────────────────────────────────────────────────────


class TestExtractDegree:
    def test_bachelor_of_technology(self):
        assert _extract_degree("Bachelor of Technology - BTech") == "Bachelor of Technology"

    def test_btech_short(self):
        assert _extract_degree("BTech Computer Science") == "Bachelor of Technology"

    def test_mtech(self):
        assert _extract_degree("Master of Technology - MTech") == "Master of Technology"

    def test_phd(self):
        assert _extract_degree("PhD in Computer Science") == "PhD"

    def test_no_degree(self):
        assert _extract_degree("Software Engineer at Google") == ""

    def test_empty(self):
        assert _extract_degree("") == ""


# ── Field of study extraction ──────────────────────────────────────────────


class TestExtractFieldOfStudy:
    def test_computer_science(self):
        assert _extract_field_of_study(
            "BTech Computer Science and Engineering"
        ) == "Computer Science and Engineering"

    def test_information_technology(self):
        assert _extract_field_of_study(
            "BTech Information Technology"
        ) == "Information Technology"

    def test_mechanical(self):
        assert _extract_field_of_study(
            "Bachelor of Technology Mechanical Engineering"
        ) == "Mechanical Engineering"

    def test_electrical(self):
        assert _extract_field_of_study(
            "BTech in Electrical Engineering"
        ) == "Electrical Engineering"

    def test_ece(self):
        assert _extract_field_of_study(
            "Electronics and Communication Engineering"
        ) == "Electronics and Communication Engineering"

    def test_no_field(self):
        assert _extract_field_of_study("Software Engineer") == ""


# ── Graduation year extraction ─────────────────────────────────────────────


class TestExtractGraduationYear:
    def test_year_range(self):
        assert _extract_graduation_year("2020 - 2024") == "2024"

    def test_year_range_older(self):
        assert _extract_graduation_year("BTech 2013 - 2017") == "2017"

    def test_expected_graduation(self):
        assert _extract_graduation_year(
            "expected to graduate in July 2026"
        ) == "2026"

    def test_abbreviated_year_with_apostrophe(self):
        assert _extract_graduation_year("", "DEEP RUDRA · B.Tech ECE'27 @ KGEC") == "2027"
        assert _extract_graduation_year("", "KGEC'26 student") == "2026"

    def test_abbreviated_year_without_apostrophe(self):
        assert _extract_graduation_year("", "TDK || KGEC ME25") == "2025"

    def test_standalone_year(self):
        assert _extract_graduation_year("KGEC class of 2019") == "2019"

    def test_year_1999(self):
        assert _extract_graduation_year("KGEC 1995 - 1999") == "1999"
        assert _extract_graduation_year("", "KGEC'99 CSE") == "1999"
        assert _extract_graduation_year("Graduated 1999") == "1999"

    def test_no_year(self):
        assert _extract_graduation_year("Software Engineer at Google") == ""

    def test_empty(self):
        assert _extract_graduation_year("") == ""


# ── Connections extraction ─────────────────────────────────────────────────


class TestExtractConnections:
    def test_numeric(self):
        assert _extract_connections("156 connections on LinkedIn.") == "156"

    def test_500_plus(self):
        assert _extract_connections("500+ connections") == "500+"

    def test_no_connections(self):
        assert _extract_connections("Just some text.") == ""


# ── Full parse_profile tests ──────────────────────────────────────────────


class TestParseProfile:
    def test_student_profile(self):
        result = parse_profile(RESULT_STUDENT)
        assert result["name"] == "Debojit Malakar"
        assert "Student" in result["headline"]
        assert result["linkedin_url"] == "https://in.linkedin.com/in/debojit-malakar-38b93b253"
        assert result["connections"] == "156"

    def test_btech_with_year(self):
        result = parse_profile(RESULT_BTECH_WITH_YEAR)
        assert result["name"] == "Ram krishna sarkar"
        assert result["degree"] == "Bachelor of Technology"
        assert result["field_of_study"] == "Information Technology"
        assert result["graduation_year"] == "2024"

    def test_professional_profile(self):
        result = parse_profile(RESULT_PROFESSIONAL)
        assert result["name"] == "Umar Hayat Khan"
        assert result["degree"] == "Bachelor of Technology"
        assert result["field_of_study"] == "Computer Science and Engineering"
        assert result["graduation_year"] == "2017"
        assert result["connections"] == "500+"

    def test_mechanical_profile(self):
        result = parse_profile(RESULT_MECHANICAL)
        assert result["name"] == "subham pal"
        assert result["field_of_study"] == "Mechanical Engineering"
        assert result["graduation_year"] == "2017"

    def test_with_company(self):
        result = parse_profile(RESULT_WITH_COMPANY)
        assert result["name"] == "Jane Doe"
        assert result["current_company"] == "Google"
        assert result["graduation_year"] == "2022"

    def test_all_fields_present(self):
        """Every profile dict must have all CSV_FIELDS keys."""
        from src.config import CSV_FIELDS

        result = parse_profile(RESULT_STUDENT)
        for field in CSV_FIELDS:
            assert field in result, f"Missing field: {field}"


# ── Filter tests ──────────────────────────────────────────────────────────


class TestFilterThrough2026:
    def test_keeps_through_2026(self):
        profiles = [
            {"name": "A", "graduation_year": "2020"},
            {"name": "B", "graduation_year": "2025"},
            {"name": "C", "graduation_year": "2026"},
        ]
        result = filter_through_2026(profiles)
        assert len(result) == 3

    def test_removes_2027_and_later(self):
        profiles = [
            {"name": "A", "graduation_year": "2027"},
            {"name": "B", "graduation_year": "2028"},
        ]
        result = filter_through_2026(profiles)
        assert len(result) == 0

    def test_keeps_unknown_year(self):
        profiles = [
            {"name": "A", "graduation_year": ""},
            {"name": "B"},
        ]
        result = filter_through_2026(profiles)
        assert len(result) == 2

    def test_mixed(self):
        profiles = [
            {"name": "A", "graduation_year": "2020"},
            {"name": "B", "graduation_year": "2026"},
            {"name": "C", "graduation_year": "2027"},
            {"name": "D", "graduation_year": ""},
        ]
        result = filter_through_2026(profiles)
        names = [p["name"] for p in result]
        assert "A" in names
        assert "B" in names
        assert "C" not in names
        assert "D" in names


# ── Validation tests ──────────────────────────────────────────────────────


class TestIsValidProfile:
    def test_valid_personal_profile(self):
        assert is_valid_profile(RESULT_STUDENT) is True

    def test_rejects_corporate_cell(self):
        assert is_valid_profile(RESULT_CORPORATE_CELL) is False

    def test_rejects_non_profile_url(self):
        result = {
            "url": "https://in.linkedin.com/school/kgec/",
            "title": "KGEC School Page",
        }
        assert is_valid_profile(result) is False

    def test_rejects_company_page(self):
        result = {
            "url": "https://in.linkedin.com/company/some-corp",
            "title": "Some Corp",
        }
        assert is_valid_profile(result) is False
