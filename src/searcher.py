"""
Search for KGEC alumni profiles on LinkedIn using Firecrawl's search API.

Strategy: LinkedIn direct scraping is blocked by Firecrawl, so we rely on
search snippets (title + description) which contain name, headline,
education, degree, year, and location data.

Multiple varied queries are generated to maximize profile discovery
across departments and graduation years.
"""

import logging
import time
from typing import Optional

from firecrawl import Firecrawl

from src.config import (
    COLLEGE_NAME,
    COLLEGE_SHORT,
    DEPARTMENTS,
    DEPARTMENT_SHORTS,
    DESIGNATIONS,
    FIRECRAWL_API_KEY,
    HIGHER_ED,
    JOB_SEEKER_STATUSES,
    MAJOR_CITIES,
    MAX_GRADUATION_YEAR,
    MIN_GRADUATION_YEAR,
    RATE_LIMIT_DELAY,
    SEARCH_LIMIT_PER_QUERY,
    TOP_EMPLOYERS,
)
from src.checkpoint import clear_checkpoint, load_checkpoint, save_checkpoint
from src.parser import is_valid_profile

logger = logging.getLogger(__name__)


def generate_queries(
    departments: Optional[list[str]] = None,
    year_start: Optional[int] = None,
    year_end: Optional[int] = None,
) -> list[str]:
    """
    Build a multi-dimensional tree of search queries designed to discover KGEC alumni.

    Uses varied combinations of college name, department, year, employer, city,
    higher-ed targets, and job-seeker/unemployed statuses to cast a wide net.
    """
    year_start = year_start or MIN_GRADUATION_YEAR
    year_end = year_end or MAX_GRADUATION_YEAR

    queries = []

    # Single-year targeting optimization
    if year_start == year_end:
        y_str = str(year_start)
        short_y = y_str[2:]

        # 1. Base year queries
        queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{y_str}"')
        queries.append(f'site:linkedin.com/in {COLLEGE_SHORT} "{y_str}"')
        queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" batch {y_str}')
        queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" class of {y_str}')
        queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" passout {y_str}')
        queries.append(f'site:linkedin.com/in {COLLEGE_SHORT} alumni {y_str}')

        # 2. Dept + Year queries
        dept_list = departments or DEPARTMENTS
        short_list = DEPARTMENT_SHORTS if departments is None else []

        for dept in dept_list:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{dept}" "{y_str}"')

        for short in short_list:
            queries.append(f'site:linkedin.com/in {COLLEGE_SHORT} {short} "{y_str}"')
            queries.append(f'site:linkedin.com/in {COLLEGE_SHORT} {short}{short_y}')
            queries.append(f'site:linkedin.com/in {COLLEGE_SHORT} {short}\'{short_y}')

        # 3. Employer + Year queries
        for emp in TOP_EMPLOYERS:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{emp}" "{y_str}"')

        # 4. Location + Year queries
        for city in MAJOR_CITIES:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{city}" "{y_str}"')

        # 5. Role + Year queries
        for role in DESIGNATIONS:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{role}" "{y_str}"')

        # 6. Status + Year queries
        for status in JOB_SEEKER_STATUSES:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{status}" "{y_str}"')
    else:
        # Multi-year range search tree
        queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" alumni')
        queries.append(f"site:linkedin.com/in {COLLEGE_SHORT} alumni")
        queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}"')
        queries.append(f"site:linkedin.com/in {COLLEGE_SHORT} Kalyani engineering")

        for year in range(year_start, year_end + 1):
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" {year}')
            queries.append(f"site:linkedin.com/in {COLLEGE_SHORT} {year}")

        dept_list = departments or DEPARTMENTS
        short_list = DEPARTMENT_SHORTS if departments is None else []

        for dept in dept_list:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{dept}"')

        for short in short_list:
            queries.append(f"site:linkedin.com/in {COLLEGE_SHORT} {short}")

        for emp in TOP_EMPLOYERS:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{emp}"')
            queries.append(f'site:linkedin.com/in {COLLEGE_SHORT} "{emp}"')

        for city in MAJOR_CITIES:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{city}"')

        for role in DESIGNATIONS:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{role}"')

        for edu in HIGHER_ED:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{edu}"')

        for status in JOB_SEEKER_STATUSES:
            queries.append(f'site:linkedin.com/in "{COLLEGE_NAME}" "{status}"')

    # Deduplicate queries while preserving order
    seen_q = set()
    unique_queries = []
    for q in queries:
        if q not in seen_q:
            seen_q.add(q)
            unique_queries.append(q)

    return unique_queries


def search_profiles(
    query: str,
    limit: int = SEARCH_LIMIT_PER_QUERY,
    api_key: Optional[str] = None,
    client: Optional[Firecrawl] = None,
) -> list[dict]:
    """
    Execute a single Firecrawl search and return the list of web results.

    Args:
        query:   The search query string.
        limit:   Max results to request (capped at 10 by Firecrawl).
        api_key: Override API key, or use config default.
        client:  Pre-built Firecrawl client (useful for testing / reuse).

    Returns:
        List of result dicts with keys: url, title, description, position.
    """
    if client is None:
        key = api_key or FIRECRAWL_API_KEY
        if not key:
            raise ValueError(
                "FIRECRAWL_API_KEY is not set. "
                "Add it to your .env file or pass it as an argument."
            )
        client = Firecrawl(api_key=key)

    logger.info("Searching: %s (limit=%d)", query, limit)

    max_retries = 3
    for attempt in range(max_retries + 1):
        try:
            response = client.search(query, limit=limit)
            break  # Success
        except Exception as e:
            error_msg = str(e)
            if "rate limit" in error_msg.lower() or "429" in error_msg:
                if attempt < max_retries:
                    wait = RATE_LIMIT_DELAY * (attempt + 2)
                    logger.warning(
                        "Rate limited on attempt %d, waiting %.0fs...",
                        attempt + 1,
                        wait,
                    )
                    time.sleep(wait)
                    continue
            logger.error("Search failed for query '%s': %s", query, e)
            return []

    # The SDK returns a SearchData pydantic model with a .web attribute
    # containing a list of SearchResultWeb objects.
    results = []
    raw = []

    # Priority 1: Pydantic SearchData model (SDK v4+)
    if hasattr(response, "web") and response.web:
        raw = response.web
    # Priority 2: dict response (older SDK or raw API)
    elif isinstance(response, dict):
        data = response.get("data", response)
        if isinstance(data, dict):
            raw = data.get("web", [])
        elif isinstance(data, list):
            raw = data
    # Priority 3: .data attribute (fallback)
    elif hasattr(response, "data") and response.data:
        raw = response.data if isinstance(response.data, list) else []

    for item in raw:
        if isinstance(item, dict):
            results.append(item)
        elif hasattr(item, "url"):
            # Pydantic SearchResultWeb object
            results.append(
                {
                    "url": getattr(item, "url", ""),
                    "title": getattr(item, "title", ""),
                    "description": getattr(item, "description", ""),
                }
            )

    return results


def discover_all_profiles(
    max_profiles: int = 100,
    departments: Optional[list[str]] = None,
    year_start: Optional[int] = None,
    year_end: Optional[int] = None,
    api_key: Optional[str] = None,
    resume: bool = False,
) -> list[dict]:
    """
    Run all generated queries, collect results, and deduplicate by URL.

    Args:
        max_profiles: Stop after collecting this many unique profiles.
        departments:  Filter to specific departments.
        year_start:   Earliest graduation year.
        year_end:     Latest graduation year.
        api_key:      Override API key.
        resume:       If True, load state from checkpoint file if available.

    Returns:
        Deduplicated list of raw search result dicts.
    """
    queries = generate_queries(departments, year_start, year_end)
    logger.info("Generated %d search queries", len(queries))

    seen_urls: set[str] = set()
    all_profiles: list[dict] = []
    start_index = 0

    if resume:
        cp = load_checkpoint()
        if cp:
            seen_urls = cp["seen_urls"]
            all_profiles = cp["profiles"]
            start_index = cp["completed_queries_count"]
            logger.info(
                "Resuming from checkpoint: %d profiles, %d queries completed.",
                len(all_profiles),
                start_index,
            )

    credits_used = 0
    key = api_key or FIRECRAWL_API_KEY
    client = Firecrawl(api_key=key) if key else None

    for i in range(start_index, len(queries)):
        query = queries[i]
        if len(all_profiles) >= max_profiles:
            logger.info(
                "Reached max_profiles=%d after %d queries", max_profiles, i
            )
            break

        results = search_profiles(query, client=client)
        credits_used += 2  # Each search costs 2 credits

        new_count = 0
        for result in results:
            url = result.get("url", "")
            if url and url not in seen_urls and is_valid_profile(result):
                seen_urls.add(url)
                all_profiles.append(result)
                new_count += 1

        logger.info(
            "Query %d/%d: %d results, %d new unique. Total: %d. Credits: %d",
            i + 1,
            len(queries),
            len(results),
            new_count,
            len(all_profiles),
            credits_used,
        )

        # Save checkpoint after each query
        save_checkpoint(seen_urls, all_profiles, i + 1)

        # Rate limiting between queries
        if i < len(queries) - 1:
            time.sleep(RATE_LIMIT_DELAY)

    logger.info(
        "Discovery complete. %d unique profiles found. %d credits used.",
        len(all_profiles),
        credits_used,
    )

    # Clear checkpoint file on clean completion
    clear_checkpoint()

    return all_profiles[:max_profiles]
