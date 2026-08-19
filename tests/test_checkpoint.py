"""
Unit tests for checkpointing and state persistence functions.
"""

import os
import pytest

from src.checkpoint import clear_checkpoint, load_checkpoint, save_checkpoint


def test_save_and_load_checkpoint(tmp_path):
    checkpoint_file = str(tmp_path / "checkpoint.json")

    seen_urls = {"https://linkedin.com/in/user1", "https://linkedin.com/in/user2"}
    profiles = [{"name": "User 1"}, {"name": "User 2"}]
    completed_queries = 5

    save_checkpoint(
        seen_urls=seen_urls,
        profiles=profiles,
        completed_queries_count=completed_queries,
        checkpoint_path=checkpoint_file,
    )

    assert os.path.exists(checkpoint_file)

    loaded = load_checkpoint(checkpoint_path=checkpoint_file)
    assert loaded is not None
    assert loaded["completed_queries_count"] == 5
    assert len(loaded["seen_urls"]) == 2
    assert len(loaded["profiles"]) == 2
    assert "https://linkedin.com/in/user1" in loaded["seen_urls"]


def test_load_non_existent_checkpoint(tmp_path):
    checkpoint_file = str(tmp_path / "non_existent.json")
    assert load_checkpoint(checkpoint_path=checkpoint_file) is None


def test_clear_checkpoint(tmp_path):
    checkpoint_file = str(tmp_path / "checkpoint.json")

    save_checkpoint(
        seen_urls={"https://linkedin.com/in/test"},
        profiles=[{"name": "Test"}],
        completed_queries_count=1,
        checkpoint_path=checkpoint_file,
    )

    assert os.path.exists(checkpoint_file)

    clear_checkpoint(checkpoint_path=checkpoint_file)
    assert not os.path.exists(checkpoint_file)
