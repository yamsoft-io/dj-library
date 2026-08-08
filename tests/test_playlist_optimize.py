from dj_library.application.services.mix_evaluation import evaluate_transition_values
from dj_library.application.use_cases.playlist_enhancements import _transition_score


def test_optimize_order_prefers_compatible_neighbors():
    good = _transition_score(
        evaluate_transition_values(
            from_bpm=128.0,
            from_camelot="8B",
            to_bpm=130.0,
            to_camelot="8A",
        )
    )
    bad = _transition_score(
        evaluate_transition_values(
            from_bpm=128.0,
            from_camelot="8B",
            to_bpm=150.0,
            to_camelot="1A",
        )
    )
    assert good > bad
