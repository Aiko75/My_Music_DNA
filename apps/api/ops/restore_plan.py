"""Validate proposed INT-06 names only. Live cluster checks are still required."""
import re
from collections.abc import Collection


def validate_plan(source: str, target: str, existing: Collection[str]) -> None:
    if source != "music_dna_m1_test":
        raise ValueError("Unexpected source")
    if not re.fullmatch(r"music_dna_m1_restore_[a-z0-9_]{1,32}", target) or target in existing:
        raise ValueError("Unsafe destination")
