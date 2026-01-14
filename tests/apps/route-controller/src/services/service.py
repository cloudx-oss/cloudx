"""Route controller demo service layer."""

from __future__ import annotations

from dataclasses import dataclass

from src.config import APPLICATION_NAME, REGION


class ApplicationService:
    """Expose basic deployment metadata used by the performance harness."""

    def __init__(self) -> None:
        self.application_name: str = APPLICATION_NAME
        self.region: str = REGION

    def describe(self) -> dict[str, str]:
        """Return metadata about the deployed application."""
        return {
            "application_name": self.application_name,
            "region": self.region,
        }
