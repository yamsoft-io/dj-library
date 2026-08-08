from dj_library.application.services.mix_evaluation import (
    DEFAULT_BPM_TOLERANCE_PERCENT,
    camelot_wheel,
    evaluate_transition_values,
    evaluate_track_transition,
    mix_guide,
    transition_summary,
)


def test_evaluate_transition_good():
    result = evaluate_transition_values(
        from_bpm=128.0,
        from_camelot="8B",
        to_bpm=130.0,
        to_camelot="8A",
    )
    assert result["status"] == "good"
    assert result["key_compatible"] is True
    assert result["bpm_compatible"] is True


def test_evaluate_transition_warn_bpm():
    result = evaluate_transition_values(
        from_bpm=128.0,
        from_camelot="8B",
        to_bpm=140.0,
        to_camelot="8B",
    )
    assert result["status"] == "warn"
    assert result["bpm_compatible"] is False
    assert result["pitch_adjust_percent"] is not None
    assert "pitch" in transition_summary(result).lower()


def test_format_pitch_hint():
    from dj_library.application.services.mix_evaluation import format_pitch_hint

    assert "Raise" in format_pitch_hint(2.5)
    assert "Lower" in format_pitch_hint(-3.0)


def test_evaluate_transition_unknown():
    result = evaluate_transition_values(
        from_bpm=None,
        from_camelot=None,
        to_bpm=None,
        to_camelot=None,
    )
    assert result["status"] == "unknown"


def test_transition_summary():
    result = evaluate_transition_values(
        from_bpm=128.0,
        from_camelot="8B",
        to_bpm=130.0,
        to_camelot="8A",
    )
    assert transition_summary(result)  # non-empty summary
    assert result["status"] == "good"


def test_mix_guide_has_features():
    guide = mix_guide()
    assert guide["bpm_tolerance_percent"] == DEFAULT_BPM_TOLERANCE_PERCENT
    assert len(guide["features"]) >= 2
    assert len(guide["statuses"]) == 3
    assert len(guide["dj_tips"]) >= 4


def test_evaluate_transition_half_double_time():
    result = evaluate_transition_values(
        from_bpm=70.0,
        from_camelot="8B",
        to_bpm=140.0,
        to_camelot="8B",
    )
    assert result["bpm_relationship"] == "double_time"
    assert result["status"] == "good"
    assert result["transition_hint"]


def test_camelot_wheel_marks_compatible_neighbors():
    wheel = camelot_wheel(active_key="8B")
    assert wheel["active_key"] == "8B"
    assert "8A" in wheel["compatible_keys"]
    active_slots = [s for s in wheel["slots"] if s["is_active"]]
    assert len(active_slots) == 1
    assert active_slots[0]["key"] == "8B"
