from __future__ import annotations

from typing import Sequence

import numpy as np


def similarity(query_embedding: Sequence[float], candidate_embedding: Sequence[float]) -> float:
    q = np.asarray(query_embedding, dtype=np.float32)
    c = np.asarray(candidate_embedding, dtype=np.float32)
    if q.size == 0 or c.size == 0:
        return 0.0
    return float(np.dot(q, c))


def as_unit_vector(vector: Sequence[float]) -> np.ndarray:
    arr = np.asarray(vector, dtype=np.float32)
    norm = np.linalg.norm(arr)
    if norm == 0:
        return arr
    return arr / norm
