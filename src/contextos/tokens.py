from __future__ import annotations

from math import ceil


class TokenCounter:
    """Provider-independent estimate: ~4 characters per token."""

    def estimate(self, text: str) -> int:
        if not text:
            return 0
        return max(1, ceil(len(text) / 4))
