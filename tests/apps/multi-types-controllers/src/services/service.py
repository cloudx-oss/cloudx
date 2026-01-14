"""Service helpers for the multi-types controllers demo."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from src.config import APPLICATION_NAME, REGION

class MultiTypeService:
    """Expose metadata used by the performance harness."""

    def __init__(self) -> None:
        self.application_name: str = APPLICATION_NAME
        self.region: str = REGION

    def describe(self, *, category: str, identifier: str, **extra: Any) -> Dict[str, Any]:
        """Return metadata about the deployed application enriched with context."""
        payload: Dict[str, Any] = {
            "application_name": self.application_name,
            "region": self.region,
            "category": category,
            "identifier": identifier,
        }
        if extra:
            payload.update(extra)
        return payload
