import importlib.util
import os
import unittest

API_PATH = os.path.join(os.path.dirname(__file__), "..", "api", "research.py")
SPEC = importlib.util.spec_from_file_location("s0_research_api", API_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ResearchApiAdapterTests(unittest.TestCase):
    def test_serverless_handler_exposes_get_post_and_options(self):
        self.assertTrue(callable(MODULE.handler.do_GET))
        self.assertTrue(callable(MODULE.handler.do_POST))
        self.assertTrue(callable(MODULE.handler.do_OPTIONS))

    def test_request_body_limit_is_bounded(self):
        self.assertEqual(MODULE.MAX_BODY_BYTES, 2_000_000)


if __name__ == "__main__":
    unittest.main()
