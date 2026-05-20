"""Credential provider abstractions.

Production integrations should plug in Passwordsafe inside the client VM.
Phase 1 only provides environment-backed credentials and a clear placeholder.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Mapping, Protocol


class CredentialProvider(Protocol):
    """Interface for resolving named secrets."""

    def get_secret(self, name: str) -> str:
        """Return a secret value for a logical name."""


@dataclass(frozen=True)
class EnvironmentCredentialProvider:
    """Resolve secrets from environment variables."""

    environ: Mapping[str, str] | None = None

    def get_secret(self, name: str) -> str:
        env = self.environ or os.environ
        try:
            return env[name]
        except KeyError as exc:
            raise KeyError(f"Missing required environment secret: {name}") from exc


class PasswordsafeCredentialProvider:
    """Placeholder for future Passwordsafe integration on the client VM."""

    def get_secret(self, name: str) -> str:
        raise NotImplementedError(
            "Passwordsafe credential retrieval is not implemented in Phase 1. "
            f"Requested secret: {name}"
        )

