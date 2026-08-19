"""
Parse Firecrawl search result snippets into structured profile data.

Each search result has:
  - title:       "Name - Headline - LinkedIn"
  - description: free-text snippet with education, location, company, etc.
  - url:         LinkedIn profile URL
"""

import re
from typing import Optional


def parse_profile(result: dict) -> dict:
    """
    Parse a single Firecrawl search result into a structured profile dict.

    Args:
        result: dict with keys 'title', 'description', 'url'.

    Returns:
        dict with keys matching config.CSV_FIELDS.
    """
    title = result.get("title", "")
    description = result.get("description", "")
    url = result.get("url", "")

    name = _extract_name(title)
    headline = _extract_headline(title)
    location = _extract_location(description)
    city, state, country = _parse_location_components(location)
    current_company = _extract_company(description, title)
    degree = _extract_degree(description)
    field_of_study = _extract_field_of_study(description)
    graduation_year = _extract_graduation_year(description, title)
    connections = _extract_connections(description)
    about_snippet = _build_about_snippet(description)

    employment_status = _infer_employment_status(
        headline=headline,
        description=description,
        company=current_company,
        graduation_year=graduation_year,
    )

    return {
        "name": name,
        "headline": headline,
        "employment_status": employment_status,
        "current_company": current_company,
        "degree": degree,
        "field_of_study": field_of_study,
        "graduation_year": graduation_year,
        "city": city,
        "state": state,
        "country": country,
        "location": location,
        "connections": connections,
        "linkedin_url": url,
        "about_snippet": about_snippet,
    }


def filter_through_2026(profiles: list[dict]) -> list[dict]:
    """
    Keep only profiles with graduation_year <= 2026.

    Profiles with no graduation year are kept (we cannot confirm they are
    post-2026, so we include them and let the user decide).
    """
    filtered = []
    for p in profiles:
        year = p.get("graduation_year", "")
        if year == "":
            # Unknown year — include by default
            filtered.append(p)
        else:
            try:
                if int(year) <= 2026:
                    filtered.append(p)
            except (ValueError, TypeError):
                # Non-numeric — include by default
                filtered.append(p)
    return filtered


def is_valid_profile(result: dict) -> bool:
    """
    Check whether a search result looks like a personal LinkedIn profile
    rather than a company page, school page, or unrelated result.
    """
    url = result.get("url", "")
    title = result.get("title", "")

    # Must be a linkedin.com/in/ URL (personal profile)
    if "/in/" not in url:
        return False

    # Skip institutional / corporate pages that sometimes appear as /in/
    lower_title = title.lower()
    skip_keywords = [
        "corporate relations cell",
        "training and placement",
        "placement cell",
        "official page",
    ]
    for kw in skip_keywords:
        if kw in lower_title:
            return False

    return True


# ── Private helpers ────────────────────────────────────────────────────────


def _extract_name(title: str) -> str:
    """
    Extract person name from title like:
      "Debojit Malakar - Student at Kalyani Government Engineering College"
      "Ram krishna sarkar - Student at Kalyani Government Engineering ..."
      "Umar Hayat Khan - Attended KALYANI GOVERNMENT ... - LinkedIn"
    """
    if not title:
        return ""

    # Remove trailing " - LinkedIn" or "- LinkedIn" if present
    title = re.sub(r"\s*-\s*LinkedIn\s*$", "", title, flags=re.IGNORECASE)

    # Name is everything before the first " - "
    parts = title.split(" - ", 1)
    name = parts[0].strip()

    # Clean up any trailing "..." artifacts
    name = re.sub(r"\.{2,}$", "", name).strip()

    return name


def _extract_headline(title: str) -> str:
    """
    Extract headline / role from title.
    The headline is the portion between the first " - " and the last " - ".
    """
    if not title:
        return ""

    # Remove trailing " - LinkedIn"
    title = re.sub(r"\s*-\s*LinkedIn\s*$", "", title, flags=re.IGNORECASE)

    parts = title.split(" - ", 1)
    if len(parts) < 2:
        return ""

    headline = parts[1].strip()
    # Remove trailing "..."
    headline = re.sub(r"\.{2,}$", "", headline).strip()

    return headline


def _extract_location(description: str) -> str:
    """
    Extract location from description patterns like:
      "Location: Kolkata"
      "Location: West Bengal, India"
      "Kolkata, West Bengal, India"
    """
    if not description:
        return ""

    # Pattern: "Location: <value>"
    m = re.search(r"Location:\s*(.+?)(?:\s*·|\s*\d+\s*(?:connections|followers)|$)", description)
    if m:
        loc = m.group(1).strip().rstrip(".")
        return loc

    # Pattern: common Indian location at end — "City, State, India"
    m = re.search(r"([A-Z][a-zA-Z\s]+,\s*(?:West Bengal|India|[A-Z][a-zA-Z\s]+),?\s*India)", description)
    if m:
        return m.group(1).strip().rstrip(".")

    return ""


def _extract_company(description: str, title: str) -> str:
    """
    Extract current company/employer from description or title.
    Patterns:
      "Experience: Google"
      "at Google"
      title: "Name - Software Engineer at Google"
    """
    if not description and not title:
        return ""

    # Pattern: "Experience: <company>"
    m = re.search(r"Experience:\s*(.+?)(?:\s*·|\s*Location|$)", description)
    if m:
        company = m.group(1).strip().rstrip(".")
        # Don't return the college as a company
        if "kalyani" not in company.lower() or "engineering" not in company.lower():
            return company

    # Pattern from headline: "Role at Company"
    headline = _extract_headline(title)
    m = re.search(r"(?:at|@)\s+(.+?)$", headline, re.IGNORECASE)
    if m:
        company = m.group(1).strip()
        if "kalyani" not in company.lower() or "engineering" not in company.lower():
            return company

    return ""


def _extract_degree(description: str) -> str:
    """
    Extract degree type from description.
    Common patterns:
      "Bachelor of Technology - BTech"
      "BTech"
      "B.Tech"
      "Master of Technology"
    """
    if not description:
        return ""

    degree_patterns = [
        (r"Master\s+of\s+Technology(?:\s*-\s*MTech)?", "Master of Technology"),
        (r"M\.?Tech", "Master of Technology"),
        (r"Bachelor\s+of\s+Technology(?:\s*-\s*BTech)?", "Bachelor of Technology"),
        (r"B\.?Tech", "Bachelor of Technology"),
        (r"Master\s+of\s+Science(?:\s*-\s*MSc)?", "Master of Science"),
        (r"M\.?Sc", "Master of Science"),
        (r"Bachelor\s+of\s+Science(?:\s*-\s*BSc)?", "Bachelor of Science"),
        (r"B\.?Sc", "Bachelor of Science"),
        (r"Master\s+of\s+Engineering", "Master of Engineering"),
        (r"M\.?E\.?", "Master of Engineering"),
        (r"Bachelor\s+of\s+Engineering", "Bachelor of Engineering"),
        (r"B\.?E\.?", "Bachelor of Engineering"),
        (r"PhD|Ph\.?\s*D", "PhD"),
    ]

    for pattern, label in degree_patterns:
        if re.search(pattern, description, re.IGNORECASE):
            return label

    return ""


def _extract_field_of_study(description: str) -> str:
    """
    Extract engineering branch / field of study from description.
    """
    if not description:
        return ""

    field_patterns = [
        (r"Computer\s+Science(?:\s+(?:and|&)\s+Engineering)?", "Computer Science and Engineering"),
        (r"Information\s+Technology", "Information Technology"),
        (r"Electronics\s+(?:and|&)\s+Communication(?:\s+Engineering)?", "Electronics and Communication Engineering"),
        (r"Electrical\s+Engineering", "Electrical Engineering"),
        (r"Mechanical\s+Engineering", "Mechanical Engineering"),
        (r"Civil\s+Engineering", "Civil Engineering"),
        (r"\bCSE\b", "Computer Science and Engineering"),
        (r"\bECE\b", "Electronics and Communication Engineering"),
        (r"\bEE\b", "Electrical Engineering"),
        (r"\bME\b", "Mechanical Engineering"),
        (r"\bCE\b", "Civil Engineering"),
        (r"\bIT\b(?!\s*(?:is|was|has|had|will|can|should|would))", "Information Technology"),
    ]

    for pattern, label in field_patterns:
        if re.search(pattern, description, re.IGNORECASE):
            return label

    return ""


def _extract_graduation_year(description: str, title: str = "") -> str:
    """
    Extract graduation year from description and title.
    Patterns:
      "2020 - 2024"  → 2024  (end year of the range)
      "2013 - 2017"  → 2017
      "expected to graduate in July 2026" → 2026
      "ECE'27"       → 2027  (abbreviated year in title/description)
      "KGEC'27"      → 2027
      "ME25"         → 2025
      standalone "2024" near degree keywords
    """
    combined = f"{title} {description}".strip()
    if not combined:
        return ""

    # Pattern: year range like "1995 - 1999" or "2020 - 2024"
    ranges = re.findall(r"(\d{4})\s*-\s*(\d{4})", combined)
    if ranges:
        # Pick the range most likely to be the graduation range
        # (end year between 1990 and 2030)
        for start, end in ranges:
            end_int = int(end)
            start_int = int(start)
            if 1990 <= end_int <= 2030 and (end_int - start_int) in range(1, 8):
                return end

    # Pattern: "graduate in <month> <year>" or "graduating in <year>"
    m = re.search(r"graduat(?:e|ing)\s+in\s+(?:\w+\s+)?(\d{4})", combined, re.IGNORECASE)
    if m:
        return m.group(1)

    # Pattern: abbreviated year like ECE'99, CSE'25, KGEC'27, ME99, IT'24
    # Matches: DEPT'YY or COLLEGE'YY (with apostrophe)
    m = re.search(r"(?:CSE|ECE|EE|ME|CE|IT|KGEC|BTech|B\.Tech|MTech|M\.Tech)[''](\d{2})\b", combined, re.IGNORECASE)
    if m:
        short_year = int(m.group(1))
        full_year = 2000 + short_year if short_year < 50 else 1900 + short_year
        return str(full_year)

    # Pattern: abbreviated year without apostrophe like ME99, CSE24
    m = re.search(r"\b(?:CSE|ECE|EE|ME|CE|IT)(\d{2})\b", combined)
    if m:
        short_year = int(m.group(1))
        if short_year >= 90 or short_year <= 35:  # Reasonable graduation year range (1990-2035)
            full_year = 1900 + short_year if short_year >= 90 else 2000 + short_year
            return str(full_year)

    # Fallback: find standalone 4-digit years near education keywords (1990-2029)
    years = re.findall(r"\b((?:199|20[0-2])\d)\b", combined)
    if years:
        # Return the latest year found (most likely graduation year)
        return max(years, key=int)

    return ""


def _extract_connections(description: str) -> str:
    """
    Extract connection count from description.
    Patterns: "156 connections", "500+ connections"
    """
    if not description:
        return ""

    m = re.search(r"(\d+\+?)\s*connections", description, re.IGNORECASE)
    if m:
        return m.group(1)

    return ""


def _build_about_snippet(description: str) -> str:
    """
    Build a cleaned-up about snippet from the description.
    Strip out already-parsed structured data to leave the useful remainder.
    """
    if not description:
        return ""

    # Clean up common structural patterns already parsed elsewhere
    snippet = description
    snippet = re.sub(r"Location:\s*.+?(?:·|$)", "", snippet)
    snippet = re.sub(r"Experience:\s*.+?(?:·|$)", "", snippet)
    snippet = re.sub(r"Education:\s*.+?(?:·|$)", "", snippet)
    snippet = re.sub(r"\d+\+?\s*connections\s+on\s+LinkedIn\.?", "", snippet, flags=re.IGNORECASE)
    snippet = re.sub(r"\d+\s*followers", "", snippet, flags=re.IGNORECASE)
    snippet = re.sub(r"View\s+\w+[''']?s?\s+profile\s+on\s+.*", "", snippet, flags=re.IGNORECASE)

    # Collapse whitespace
    snippet = re.sub(r"\s+", " ", snippet).strip()
    snippet = snippet.strip("·").strip()

    return snippet if len(snippet) > 5 else ""


def _parse_location_components(location: str) -> tuple[str, str, str]:
    """
    Split location string into (city, state, country).
    Examples:
      "Kolkata, West Bengal, India" -> ("Kolkata", "West Bengal", "India")
      "Bangalore, India" -> ("Bangalore", "", "India")
      "700060" -> ("", "", "")
    """
    if not location:
        return "", "", ""

    # If it's purely digits/pincode, return empty
    if location.strip().isdigit():
        return "", "", ""

    parts = [p.strip() for p in location.split(",") if p.strip()]
    if not parts:
        return "", "", ""

    if len(parts) >= 3:
        return parts[0], parts[1], parts[2]
    elif len(parts) == 2:
        # Check if second part is a known country
        if parts[1].lower() in ["india", "usa", "united states", "uk", "united kingdom", "canada", "germany", "singapore"]:
            return parts[0], "", parts[1]
        else:
            return parts[0], parts[1], ""
    else:
        # Single location element
        val = parts[0]
        if val.lower() in ["india", "usa", "united states", "uk", "germany", "canada", "singapore"]:
            return "", "", val
        return val, "", ""


def _infer_employment_status(
    headline: str,
    description: str,
    company: str,
    graduation_year: str,
) -> str:
    """
    Classify profile into one of:
      - "Employed"
      - "Seeking Opportunities"
      - "Higher Education / Exam Aspirant"
      - "Unknown"
    """
    text = f"{headline} {description}".lower()

    # 1. Seeking Opportunities
    seeking_keywords = [
        "open to work", "looking for opportunities", "seeking opportunities",
        "actively seeking", "job seeker", "fresher", "looking for role",
        "open for opportunities"
    ]
    if any(k in text for k in seeking_keywords):
        return "Seeking Opportunities"

    # 2. Higher Education / Exam Aspirant
    study_keywords = [
        "gate aspirant", "preparing for gate", "upsc", "govt job aspirant",
        "phd scholar", "research scholar", "pursuing ms", "pursuing mtech",
        "iit", "iisc", "iim", "nit"
    ]
    if any(k in text for k in study_keywords):
        return "Higher Education / Exam Aspirant"

    # 3. Employed
    if company:
        return "Employed"

    employed_keywords = [
        "engineer", "developer", "analyst", "consultant", "manager",
        "architect", "lead", "designer", "trainee", "associate", "officer",
        "specialist", "scientist", "founder", "cto", "ceo"
    ]
    if any(k in headline.lower() for k in employed_keywords):
        if "student" not in headline.lower():
            return "Employed"

    # 4. Fallback logic based on year
    if graduation_year:
        try:
            yr = int(graduation_year)
            if yr in [2025, 2026]:
                return "Seeking Opportunities"
        except ValueError:
            pass

    return "Unknown"
