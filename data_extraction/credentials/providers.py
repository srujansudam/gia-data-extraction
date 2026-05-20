"""Credential provider abstractions.

Production integrations should plug in Passwordsafe inside the client VM.
Phase 1 only provides environment-backed credentials and a clear placeholder.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
import subprocess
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


@dataclass(frozen=True)
class PasswordsafeCommandCredentialProvider:
    """Resolve secrets by calling a local Passwordsafe command/script."""

    command: str
    timeout_seconds: int = 30
    reference_argument_template: str = "{secret_ref}"

    def get_secret(self, name: str) -> str:
        argument = self.reference_argument_template.format(secret_ref=name)
        try:
            result = subprocess.run(
                [self.command, argument],
                check=False,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"Passwordsafe command timed out retrieving secret reference: {name}"
            ) from exc
        except OSError as exc:
            raise RuntimeError(
                f"Passwordsafe command failed to start for secret reference: {name}"
            ) from exc

        if result.returncode != 0:
            stderr = (result.stderr or "").strip()
            diagnostic = f" stderr={stderr}" if stderr else ""
            raise RuntimeError(
                "Passwordsafe command failed retrieving secret reference: "
                f"{name}.{diagnostic}"
            )

        secret = result.stdout.strip()
        if not secret:
            raise RuntimeError(
                f"Passwordsafe command returned an empty secret for reference: {name}"
            )
        return secret


class PasswordsafeApiCredentialProvider:
    """Placeholder for future Passwordsafe API integration."""

    def get_secret(self, name: str) -> str:
        raise NotImplementedError(
            "Passwordsafe API credential retrieval is not implemented in Phase 1 yet. "
            f"Requested secret: {name}"
        )


PasswordsafeCredentialProvider = PasswordsafeApiCredentialProvider
