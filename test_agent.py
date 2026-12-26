import unittest
from agent import init_db, lookup_site, dispatch


class AgentTests(unittest.TestCase):
    def test_lookup(self):
        with init_db() as db:
            self.assertEqual(lookup_site(db, "London")["name"], "london")
            self.assertIn("error", lookup_site(db, "unknown"))
            self.assertIn("error", dispatch(db, "unknown", {}))

    def test_tool_dispatch_uses_database(self):
        with init_db() as db:
            result = dispatch(db, "lookup_site", {"name": "Paris"})
            self.assertEqual(result["name"], "paris")
            self.assertAlmostEqual(result["latitude"], 48.86)
