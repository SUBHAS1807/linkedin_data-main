"""
Configuration constants for the KGEC LinkedIn Alumni Scraper.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Firecrawl API ──────────────────────────────────────────────────────────
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")

# ── College Details ────────────────────────────────────────────────────────
COLLEGE_NAME = "Kalyani Government Engineering College"
COLLEGE_SHORT = "KGEC"

# ── Departments to search across ───────────────────────────────────────────
DEPARTMENTS = [
    "Computer Science",
    "Information Technology",
    "Electronics and Communication",
    "Electrical Engineering",
    "Mechanical Engineering",
    "Civil Engineering",
]

# Short labels used in alternative search queries
DEPARTMENT_SHORTS = [
    "CSE",
    "IT",
    "ECE",
    "EE",
    "ME",
    "CE",
]

# ── Target Employers (where KGEC alumni commonly work) ─────────────────────
TOP_EMPLOYERS = [
    "TCS", "Tata Consultancy Services",
    "Cognizant", "CTS",
    "Wipro",
    "Infosys",
    "Accenture",
    "Capgemini",
    "LTI Mindtree", "LTIMindtree",
    "Tech Mahindra",
    "IBM",
    "PwC", "PricewaterhouseCoopers",
    "Deloitte",
    "EY", "Ernst & Young",
    "KPMG",
    "Google",
    "Amazon",
    "Microsoft",
    "Oracle",
    "Cisco",
    "Samsung",
    "Qualcomm",
    "Texas Instruments",
    "Intel",
    "AMD",
    "Micron",
    "TDK",
    "NVIDIA",
    "Ericsson",
    "Nokia",
    "Siemens",
    "Tata Steel",
    "HAL", "Hindustan Aeronautics",
    "ISRO",
    "BARC",
    "BHEL",
    "IOCL", "Indian Oil",
    "WBSEDCL",
    "SAIL", "Steel Authority",
]

# ── Target Cities / Hubs ───────────────────────────────────────────────────
MAJOR_CITIES = [
    "Kolkata",
    "Bengaluru", "Bangalore",
    "Hyderabad",
    "Pune",
    "Gurgaon", "Gurugram", "Noida", "Delhi NCR",
    "Mumbai",
    "Chennai",
    "USA", "United States",
    "United Kingdom", "UK",
    "Germany",
    "Canada",
    "Singapore",
]

# ── Designations / Roles ───────────────────────────────────────────────────
DESIGNATIONS = [
    "Software Engineer",
    "Senior Software Engineer",
    "Software Development Engineer", "SDE",
    "System Engineer", "Assistant System Engineer",
    "Graduate Engineer Trainee", "GET",
    "Data Scientist", "Data Engineer", "Data Analyst",
    "DevOps Engineer", "Cloud Engineer",
    "Product Manager", "Project Manager",
    "Consultant", "Senior Consultant",
    "Analyst",
    "Research Scholar", "PhD Scholar",
    "Assistant Professor", "Lecturer",
    "Founder", "Co-Founder", "CEO", "CTO",
]

# ── Higher Education Institutions ──────────────────────────────────────────
HIGHER_ED = [
    "IIT", "Indian Institute of Technology",
    "IISc", "Indian Institute of Science",
    "IIM",
    "NIT",
    "Jadavpur University",
    "MS", "Master of Science",
    "PhD",
]

# ── Job Seeker / Unemployed / Exam Aspirant Statuses ────────────────────────
JOB_SEEKER_STATUSES = [
    "Open to work",
    "Looking for opportunities",
    "Actively seeking",
    "Job Seeker",
    "Fresher",
    "GATE Aspirant", "Preparing for GATE",
    "UPSC", "Govt Job Aspirant",
    "Freelance", "Self-employed",
]

# ── Year range ─────────────────────────────────────────────────────────────
# We want alumni who passed out between 1999 and 2026.
MIN_GRADUATION_YEAR = 1999
MAX_GRADUATION_YEAR = 2026  # inclusive

# ── Search settings ────────────────────────────────────────────────────────
# Maximum results per individual search call (Firecrawl cap is 10 per call)
SEARCH_LIMIT_PER_QUERY = 10

# Seconds to wait between API calls to respect rate limits
# Free tier: 10 requests/min → need ~7s between calls
RATE_LIMIT_DELAY = 7.0

# Default maximum total profiles to collect
DEFAULT_MAX_PROFILES = 100

# ── Output & Checkpointing ──────────────────────────────────────────────────
DEFAULT_OUTPUT_DIR = "output"
CHECKPOINT_FILE = ".firecrawl/checkpoint.json"

# ── CSV columns in order ──────────────────────────────────────────────────
CSV_FIELDS = [
    "name",
    "headline",
    "employment_status",
    "current_company",
    "degree",
    "field_of_study",
    "graduation_year",
    "city",
    "state",
    "country",
    "location",
    "connections",
    "linkedin_url",
    "about_snippet",
]
