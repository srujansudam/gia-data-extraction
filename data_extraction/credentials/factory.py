"""Credential provider factory."""

from __future__ import annotations

from data_extraction.config.settings import ExtractionConfig
from data_extraction.credentials.providers import (
    CredentialProvider,
    EnvironmentCredentialProvider,
    PasswordsafeApiCredentialProvider,
    PasswordsafeCommandCredentialProvider,
)


def build_credential_provider(config: ExtractionConfig) -> CredentialProvider:
    provider_type = config.credential_provider_type
    if provider_type == "env":
        return EnvironmentCredentialProvider()
    if provider_type == "passwordsafe_command":
        if not config.passwordsafe_command:
            raise ValueError("passwordsafe_command provider requires passwordsafe_command.")
        return PasswordsafeCommandCredentialProvider(
            command=config.passwordsafe_command,
            timeout_seconds=config.passwordsafe_timeout_seconds,
            reference_argument_template=config.passwordsafe_reference_argument_template,
        )
    if provider_type == "passwordsafe_api":
        return PasswordsafeApiCredentialProvider()
    raise ValueError(f"Unsupported credential provider type: {provider_type}")

