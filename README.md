# KGEC LinkedIn Alumni Scraper

Discover and export LinkedIn profiles of **Kalyani Government Engineering College (KGEC)** alumni who graduated before 2026. Uses [Firecrawl](https://firecrawl.dev) search API to find profiles and parses search snippets into structured CSV data.

## How It Works

1. **Search** — generates varied queries (`site:linkedin.com/in "Kalyani Government Engineering College"` + department/year/role keywords) via Firecrawl's search API
2. **Parse** — extracts structured fields (name, headline, degree, field of study, graduation year, location, company, connections) from search result titles and descriptions using regex
3. **Export** — writes deduplicated, sorted profiles to a timestamped CSV file

> **Note:** LinkedIn direct scraping is blocked by Firecrawl. This tool relies on search snippets, which provide good metadata but not full profile content.

## Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Set your Firecrawl API key in .env
echo "FIRECRAWL_API_KEY=fc-your-key-here" > .env
```

## Usage

```bash
# Default: scrape up to 100 profiles, all departments, years 2000-2025
python -m src.main

# Limit results
python -m src.main --max-results 50

# Filter by department
python -m src.main --departments CSE IT ECE

# Filter by graduation year range
python -m src.main --year-range 2018-2025

# Custom output path
python -m src.main --output output/my_results.csv

# Verbose logging
python -m src.main --max-results 20 --verbose
```

## Output

CSV files are saved to the `output/` directory with timestamped filenames:

```
output/kgec_alumni_20260810_153000.csv
```

### CSV Fields

| Field | Description |
|---|---|
| `name` | Full name |
| `headline` | LinkedIn headline (role/title) |
| `linkedin_url` | Profile URL |
| `location` | City, state, or country |
| `current_company` | Current employer |
| `degree` | Degree type (BTech, MTech, etc.) |
| `field_of_study` | Engineering branch |
| `graduation_year` | Year of graduation |
| `connections` | Connection count |
| `about_snippet` | Additional profile info |

## Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_parser.py -v
```

## Project Structure

```
linkedin_scraper/
├── .env                    # API key (not committed)
├── requirements.txt        # Dependencies
├── src/
│   ├── config.py           # Constants and settings
│   ├── searcher.py         # Firecrawl search queries
│   ├── parser.py           # Snippet → structured data
│   ├── exporter.py         # CSV export
│   └── main.py             # CLI entry point
├── tests/
│   ├── test_parser.py      # Parser unit tests
│   ├── test_exporter.py    # Exporter unit tests
│   └── test_searcher.py    # Searcher unit tests (mocked)
└── output/                 # Generated CSV files
```

## Credits

Each Firecrawl search costs **2 credits**. A typical run with 100 max results uses 20-60 credits depending on how many queries are needed before hitting the cap.
