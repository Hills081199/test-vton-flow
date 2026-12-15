import numpy as np

from von_core.types import PersonPose


def _pose(body_scores):
    s = np.zeros(133, np.float32)
    s[:17] = body_scores
    return PersonPose(keypoints=np.zeros((133, 2), np.float32), scores=s)


def test_top_score_not_penalised_by_out_of_frame_parts():
    # lower body only: hips/knees/ankles confident, everything else ~0
    low = [0.0] * 11 + [0.9] * 6
    assert _pose(low).mean_body_score < 0.4          # plain mean punishes it
    assert _pose(low).top_body_score(6) >= 0.85      # top-k does not


def test_top_score_still_low_for_empty_detection():
    assert _pose([0.05] * 17).top_body_score(8) < 0.25
