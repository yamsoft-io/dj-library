from dj_library.application.services.pitch_notation import (
    bpm_compatible,
    bpm_relationship,
    camelot_compatible,
    compatible_camelot_codes,
)


def test_compatible_camelot_codes():
    codes = compatible_camelot_codes("8B")
    assert "8B" in codes
    assert "8A" in codes
    assert "7B" in codes
    assert "9B" in codes


def test_camelot_compatible():
    assert camelot_compatible("8B", "8A")
    assert camelot_compatible("8B", "9B")
    assert not camelot_compatible("8B", "10A")


def test_bpm_compatible():
    assert bpm_compatible(128.0, 130.0, tolerance_percent=6.0)
    assert not bpm_compatible(128.0, 140.0, tolerance_percent=6.0)


def test_bpm_relationship():
    assert bpm_relationship(128.0, 130.0) == "same"
    assert bpm_relationship(70.0, 140.0) == "double_time"
