import os
import unittest
from unittest.mock import patch

from tw_swing.supabase_reader import (
    SourceConfigurationError,
    inspect_source_readiness,
)


class SupabaseSourceReadinessTests(unittest.TestCase):
    def test_missing_credentials_fail_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SourceConfigurationError):
                inspect_source_readiness()

    def test_missing_publishable_key_fails_closed(self):
        with patch.dict(os.environ, {"SUPABASE_URL": "https://example.supabase.co"}, clear=True):
            with self.assertRaises(SourceConfigurationError):
                inspect_source_readiness()


if __name__ == "__main__":
    unittest.main()
