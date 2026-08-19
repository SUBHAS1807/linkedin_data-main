"""
Checkpointing and state persistence for the KGEC LinkedIn Alumni Scraper.

Saves progress after each query batch to allow pausing and resuming.
"""

import json
import logging
import os
from typing import Optional

from src.config import CHECKPOINT_FILE

logger = logging.getLogger(__name__)


def save_checkpoint(
    seen_urls: set[str],
    profiles: list[dict],
    completed_queries_count: int,
    checkpoint_path: str = CHECKPOINT_FILE,
) -> None:
    """Save progress state to a JSON checkpoint file."""
    parent = os.path.dirname(checkpoint_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    data = {
        "completed_queries_count": completed_queries_count,
        "seen_urls": list(seen_urls),
        "profiles": profiles,
    }

    try:
        with open(checkpoint_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.debug(
            "Saved checkpoint: %d profiles, %d queries completed.",
            len(profiles),
            completed_queries_count,
        )
    except Exception as e:
        logger.warning("Failed to save checkpoint: %s", e)


def load_checkpoint(
    checkpoint_path: str = CHECKPOINT_FILE,
) -> Optional[dict]:
    """
    Load saved checkpoint state if it exists.

    Returns:
        dict with keys 'completed_queries_count', 'seen_urls' (set), 'profiles' (list)
        or None if checkpoint file does not exist.
    """
    if not os.path.exists(checkpoint_path):
        return None

    try:
        with open(checkpoint_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return {
            "completed_queries_count": data.get("completed_queries_count", 0),
            "seen_urls": set(data.get("seen_urls", [])),
            "profiles": data.get("profiles", []),
        }
    except Exception as e:
        logger.warning("Failed to load checkpoint from %s: %s", checkpoint_path, e)
        return None


def clear_checkpoint(checkpoint_path: str = CHECKPOINT_FILE) -> None:
    """Remove checkpoint file upon clean completion."""
    if os.path.exists(checkpoint_path):
        try:
            os.remove(checkpoint_path)
            logger.info("Cleared checkpoint file %s", checkpoint_path)
        except Exception as e:
            logger.warning("Could not clear checkpoint file: %s", e)
