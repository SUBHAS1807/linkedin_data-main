"""
CLI entry point for the KGEC LinkedIn Alumni Scraper.

Usage:
    python -m src.main --year 2000 --max-results 50 --format all
    python -m src.main --year 2020 --max-results 100
    python -m src.main --year-range 2018-2026
"""

import argparse
import logging
import os
import sys

from src.analytics import generate_summary_report
from src.config import DEFAULT_MAX_PROFILES, DEFAULT_OUTPUT_DIR, MAX_GRADUATION_YEAR, MIN_GRADUATION_YEAR
from src.exporter import export_data
from src.parser import filter_through_2026, parse_profile
from src.searcher import discover_all_profiles


def setup_logging(verbose: bool = False) -> None:
    """Configure logging for the scraper."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Scrape KGEC alumni profiles from LinkedIn via Firecrawl search.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python -m src.main --year 2000 --max-results 50 --format all
  python -m src.main --year 2020 --max-results 100
  python -m src.main --departments CSE IT ECE
  python -m src.main --year-range 2018-2026
        """,
    )

    parser.add_argument(
        "--year", "-y",
        type=int,
        default=None,
        help="Target a specific graduation year (e.g. --year 2000 or --year 2020)",
    )

    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_PROFILES,
        help=f"Maximum profiles to collect (default: {DEFAULT_MAX_PROFILES})",
    )

    parser.add_argument(
        "--departments",
        nargs="+",
        default=None,
        help="Filter by departments (e.g., CSE IT ECE). Default: all",
    )

    parser.add_argument(
        "--year-range",
        type=str,
        default=None,
        help=(
            f"Graduation year range as START-END "
            f"(default: {MIN_GRADUATION_YEAR}-{MAX_GRADUATION_YEAR})"
        ),
    )

    parser.add_argument(
        "--format", "-f",
        choices=["csv", "json", "all"],
        default="csv",
        help="Export file format: 'csv', 'json', or 'all' (default: csv)",
    )

    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume scraping from last saved checkpoint if available",
    )

    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Disable automatic generation of Markdown analytics summary report",
    )

    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help=f"Output file path (default: {DEFAULT_OUTPUT_DIR}/alumni_<year>.<ext>)",
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Output directory for files (default: {DEFAULT_OUTPUT_DIR})",
    )

    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="Firecrawl API key (overrides .env)",
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose/debug logging",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Run the scraper pipeline."""
    args = parse_args(argv)
    setup_logging(args.verbose)

    logger = logging.getLogger("scraper")

    # Determine target year range
    year_start = MIN_GRADUATION_YEAR
    year_end = MAX_GRADUATION_YEAR

    if args.year is not None:
        year_start = args.year
        year_end = args.year
    elif args.year_range:
        try:
            parts = args.year_range.split("-")
            year_start = int(parts[0])
            year_end = int(parts[1])
        except (ValueError, IndexError):
            logger.error(
                "Invalid year range format: '%s'. Use START-END (e.g., 2018-2026)",
                args.year_range,
            )
            sys.exit(1)

    # ── Step 1: Discover profiles ──────────────────────────────────────
    logger.info("=" * 60)
    logger.info("KGEC LinkedIn Alumni Scraper")
    logger.info("=" * 60)
    logger.info("Max profiles:  %d", args.max_results)
    if year_start == year_end:
        logger.info("Target Year:   %d", year_start)
    else:
        logger.info("Year range:    %d-%d", year_start, year_end)
    logger.info("Departments:   %s", args.departments or "All")
    logger.info("Format:        %s", args.format)
    logger.info("Resume mode:   %s", "Enabled" if args.resume else "Disabled")
    logger.info("=" * 60)

    logger.info("Step 1/3: Discovering profiles via Firecrawl search...")
    raw_results = discover_all_profiles(
        max_profiles=args.max_results,
        departments=args.departments,
        year_start=year_start,
        year_end=year_end,
        api_key=args.api_key,
        resume=args.resume,
    )

    if not raw_results:
        logger.warning("No profiles found for query parameters.")
        sys.exit(0)

    logger.info("Found %d unique profiles from search.", len(raw_results))

    # ── Step 2: Parse search snippets ──────────────────────────────────
    logger.info("Step 2/3: Parsing & enriching profile data...")
    parsed_profiles = [parse_profile(r) for r in raw_results]

    filtered = filter_through_2026(parsed_profiles)
    logger.info(
        "Parsed %d profiles, %d pass through-2026 filter.",
        len(parsed_profiles),
        len(filtered),
    )

    if not filtered:
        logger.warning("No profiles remain after filtering. Exiting.")
        sys.exit(0)

    # ── Step 3: Determine output path naming ───────────────────────────
    output_path = args.output
    if output_path is None:
        if year_start == year_end:
            output_path = os.path.join(args.output_dir, f"alumni_{year_start}.csv")

    logger.info("Step 3/3: Exporting data (format: %s)...", args.format)
    exported_files = export_data(
        filtered,
        fmt=args.format,
        output_path=output_path,
        output_dir=args.output_dir,
    )

    logger.info("=" * 60)
    logger.info("Done! Exported %d alumni profiles to:", len(filtered))
    for f in exported_files:
        logger.info("  - %s", f)

    # ── Step 4: Summary Report ──────────────────────────────────────────
    if not args.no_report:
        report_path = None
        if year_start == year_end:
            report_path = os.path.join(args.output_dir, f"alumni_{year_start}_summary.md")

        report_path = generate_summary_report(
            filtered,
            output_path=report_path,
            output_dir=args.output_dir,
        )
        logger.info("Generated Analytics Summary Report:")
        logger.info("  - %s", report_path)

    logger.info("=" * 60)

    # Print summary stats
    years = [p["graduation_year"] for p in filtered if p["graduation_year"]]
    if years:
        logger.info("Year range in data: %s — %s", min(years), max(years))

    departments_found = set(
        p["field_of_study"] for p in filtered if p["field_of_study"]
    )
    if departments_found:
        logger.info("Departments found: %s", ", ".join(sorted(departments_found)))


if __name__ == "__main__":
    main()
