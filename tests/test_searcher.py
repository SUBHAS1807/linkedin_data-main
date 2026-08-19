"""
Unit tests for the searcher module.

Uses mocks for Firecrawl API calls to avoid consuming credits.
"""

from unittest.mock import MagicMock, patch

import pytest

from src.searcher import discover_all_profiles, generate_queries, search_profiles


# ── Query generation tests ─────────────────────────────────────────────────


class TestGenerateQueries:
    def test_returns_non_empty_list(self):
        queries = generate_queries()
        assert len(queries) > 0

    def test_all_queries_are_strings(self):
        queries = generate_queries()
        for q in queries:
            assert isinstance(q, str)

    def test_queries_target_linkedin(self):
        queries = generate_queries()
        for q in queries:
            assert "site:linkedin.com/in" in q

    def test_queries_mention_college(self):
        queries = generate_queries()
        has_college = any(
            "Kalyani Government Engineering College" in q or "KGEC" in q
            for q in queries
        )
        assert has_college

    def test_department_filter(self):
        queries = generate_queries(departments=["Computer Science"])
        dept_queries = [q for q in queries if "Computer Science" in q]
        assert len(dept_queries) >= 1

    def test_year_range_queries(self):
        queries = generate_queries(year_start=2020, year_end=2022)
        year_queries = [q for q in queries if "2020" in q or "2021" in q or "2022" in q]
        assert len(year_queries) >= 1

    def test_broad_queries_included(self):
        queries = generate_queries()
        broad = [q for q in queries if "alumni" in q]
        assert len(broad) >= 1

    def test_role_queries_included(self):
        queries = generate_queries()
        role = [
            q
            for q in queries
            if any(r in q.lower() for r in ["software engineer", "developer", "analyst"])
        ]
        assert len(role) >= 1


# ── Search profiles tests (mocked) ────────────────────────────────────────


class TestSearchProfiles:
    def test_returns_results_from_dict_response(self):
        mock_client = MagicMock()
        mock_client.search.return_value = {
            "data": {
                "web": [
                    {
                        "url": "https://linkedin.com/in/test-1",
                        "title": "Test User - Engineer",
                        "description": "Test description",
                    }
                ]
            }
        }

        results = search_profiles("test query", client=mock_client)
        assert len(results) == 1
        assert results[0]["url"] == "https://linkedin.com/in/test-1"

    def test_handles_empty_response(self):
        mock_client = MagicMock()
        mock_client.search.return_value = {"data": {"web": []}}

        results = search_profiles("test query", client=mock_client)
        assert results == []

    def test_handles_api_exception(self):
        mock_client = MagicMock()
        mock_client.search.side_effect = Exception("API Error")

        results = search_profiles("test query", client=mock_client)
        assert results == []

    def test_handles_object_response(self):
        """Handle case where SDK returns SearchData pydantic model with .web attribute."""
        mock_item = MagicMock()
        mock_item.url = "https://linkedin.com/in/obj-test"
        mock_item.title = "Object Test"
        mock_item.description = "Description"

        mock_response = MagicMock()
        mock_response.web = [mock_item]

        mock_client = MagicMock()
        mock_client.search.return_value = mock_response

        results = search_profiles("test query", client=mock_client)
        assert len(results) == 1
        assert results[0]["url"] == "https://linkedin.com/in/obj-test"

    def test_raises_without_api_key(self):
        with patch("src.searcher.FIRECRAWL_API_KEY", ""):
            with pytest.raises(ValueError, match="FIRECRAWL_API_KEY"):
                search_profiles("test query")


# ── Discover all profiles tests (mocked) ──────────────────────────────────


class TestDiscoverAllProfiles:
    @patch("src.searcher.RATE_LIMIT_DELAY", 0)  # Disable delays in tests
    @patch("src.searcher.Firecrawl")
    def test_deduplicates_results(self, mock_firecrawl_cls):
        """Results with the same URL across queries should be deduplicated."""
        mock_client = MagicMock()
        mock_firecrawl_cls.return_value = mock_client

        # Return the same profile from every search call
        mock_client.search.return_value = {
            "data": {
                "web": [
                    {
                        "url": "https://linkedin.com/in/duplicate-user",
                        "title": "Duplicate User - Student at KGEC",
                        "description": "Location: Kolkata",
                    }
                ]
            }
        }

        results = discover_all_profiles(
            max_profiles=50, api_key="fc-test"
        )

        # Should only have 1 unique profile despite multiple queries
        assert len(results) == 1
        assert results[0]["url"] == "https://linkedin.com/in/duplicate-user"

    @patch("src.searcher.RATE_LIMIT_DELAY", 0)
    @patch("src.searcher.Firecrawl")
    def test_respects_max_profiles(self, mock_firecrawl_cls):
        """Should stop when max_profiles is reached."""
        mock_client = MagicMock()
        mock_firecrawl_cls.return_value = mock_client

        call_count = 0

        def mock_search(query, limit=10):
            nonlocal call_count
            call_count += 1
            return {
                "data": {
                    "web": [
                        {
                            "url": f"https://linkedin.com/in/user-{call_count}-{i}",
                            "title": f"User {call_count}-{i} - Student at KGEC",
                            "description": "Location: Kolkata",
                        }
                        for i in range(5)
                    ]
                }
            }

        mock_client.search.side_effect = mock_search

        results = discover_all_profiles(
            max_profiles=3, api_key="fc-test"
        )

        assert len(results) <= 3

    @patch("src.searcher.RATE_LIMIT_DELAY", 0)
    @patch("src.searcher.Firecrawl")
    def test_filters_non_profile_urls(self, mock_firecrawl_cls):
        """Should skip school/company pages and corporate cell profiles."""
        mock_client = MagicMock()
        mock_firecrawl_cls.return_value = mock_client

        mock_client.search.return_value = {
            "data": {
                "web": [
                    {
                        "url": "https://linkedin.com/in/real-person",
                        "title": "Real Person - Engineer",
                        "description": "Test",
                    },
                    {
                        "url": "https://linkedin.com/school/kgec/",
                        "title": "KGEC School Page",
                        "description": "School",
                    },
                    {
                        "url": "https://linkedin.com/in/corporate-cell",
                        "title": "Corporate Relations Cell - KGEC",
                        "description": "Cell",
                    },
                ]
            }
        }

        results = discover_all_profiles(
            max_profiles=50, api_key="fc-test"
        )

        urls = [r["url"] for r in results]
        assert "https://linkedin.com/in/real-person" in urls
        assert "https://linkedin.com/school/kgec/" not in urls
