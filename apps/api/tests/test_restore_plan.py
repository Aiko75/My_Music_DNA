"""Dry-run contract for INT-06. No connections, files or subprocesses."""
import pytest

from ops.restore_plan import validate_plan


@pytest.mark.parametrize("name", [
    "music_dna_dev", "music_dna_m1_test", "music_dna_m1_replay", "music_dna_shadow",
    "music_dna_m1_restore_taken", "music_dna_m1_restore_" + "x" * 64, "",
])
def test_reject_unsafe_restore(name):
    with pytest.raises(ValueError):
        validate_plan("music_dna_m1_test", name, {"music_dna_m1_restore_taken"})


def test_only_test_source():
    target = "music_dna_m1_restore_run01"
    validate_plan("music_dna_m1_test", target, set())
    with pytest.raises(ValueError):
        validate_plan("music_dna_dev", target, set())
