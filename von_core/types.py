from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

import numpy as np

CATEGORIES = ("top", "bottom", "one_piece", "shoes")
LENGTHS = ("short", "long")


@dataclass
class PersonPose:
    """keypoints: (133, 2) pixel xy; scores: (133,) in [0, 1]."""
    keypoints: np.ndarray
    scores: np.ndarray

    @property
    def mean_body_score(self) -> float:
        return float(np.mean(self.scores[:17]))

    def top_body_score(self, k: int = 8) -> float:
        """Mean of the k most confident body points (0-16). Unlike the plain mean it does not penalise photos
        where part of the body is legitimately out of frame (upper-body-only or lower-body-only photos)."""
        return float(np.mean(np.sort(self.scores[:17])[-max(1, k):]))


@dataclass
class Item:
    category: str
    image_path: str
    length: Optional[str] = None          # bottoms / one_piece: short | long
    photo_type: str = "auto"              # auto | flat_lay | model

    def __post_init__(self) -> None:
        if self.category not in CATEGORIES:
            raise ValueError(f"unsupported category: {self.category}")
        if self.length is not None and self.length not in LENGTHS:
            raise ValueError(f"unsupported length: {self.length}")


@dataclass
class Issue:
    code: str
    severity: str                         # block | warn
    target: str                           # person | garment:<index>
    message_vi: str
    message_en: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EligibilityReport:
    ok: bool
    status: str                           # pass | retake_person | replace_garment | retake_both
    issues: List[Issue]
    regions: Dict[str, Any]
    timings_ms: Dict[str, float]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
