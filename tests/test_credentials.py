import unittest

from data_extraction.credentials import (
    EnvironmentCredentialProvider,
    PasswordsafeCredentialProvider,
)


class CredentialProviderTests(unittest.TestCase):
    def test_environment_credential_provider_returns_secret(self):
        provider = EnvironmentCredentialProvider({"GIA_TEST_SECRET": "value"})

        self.assertEqual(provider.get_secret("GIA_TEST_SECRET"), "value")

    def test_environment_credential_provider_raises_for_missing_secret(self):
        provider = EnvironmentCredentialProvider({})

        with self.assertRaisesRegex(KeyError, "Missing required environment secret"):
            provider.get_secret("GIA_TEST_SECRET")

    def test_passwordsafe_provider_is_phase_1_placeholder(self):
        provider = PasswordsafeCredentialProvider()

        with self.assertRaisesRegex(NotImplementedError, "not implemented in Phase 1"):
            provider.get_secret("ORACLE_PASSWORD")


if __name__ == "__main__":
    unittest.main()

