import os
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient

from web import main


class ShellTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("STRAVA_CLIENT_ID", None)
        os.environ.pop("STRAVA_CLIENT_SECRET", None)
        main.reset_state()
        self.client = TestClient(main.app)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_page_has_layout_and_defaults(self):
        html = self.client.get("/").text
        for needle in ['id="side"', 'id="main"', 'id="toasts"', "Activity wheel", "Drop GPX files here",
                       "Your wheel appears here", 'name="output" value="png" checked',
                       'name="background" value="dark" checked', "Make wheel", "/static/htmx.min.js"]:
            self.assertIn(needle, html)

    def test_strava_not_set_up_message(self):
        html = self.client.get("/source/strava").text
        self.assertIn("Strava is not set up.", html)

    def test_strava_tab_with_credentials_shows_fetch_form(self):
        with patch.dict(os.environ, {"STRAVA_CLIENT_ID": "123", "STRAVA_CLIENT_SECRET": "s"}):
            main.reset_state()
            html = TestClient(main.app).get("/source/strava").text
        self.assertIn("Include commutes", html)
        self.assertIn("Fetch rides", html)

    def test_unknown_source_is_404(self):
        self.assertEqual(self.client.get("/source/ftp").status_code, 404)

    def test_tokens_css_is_the_design_profile_copy(self):
        repo = Path(__file__).resolve().parents[1]
        self.assertEqual((repo / "src/web/static/tokens.css").read_bytes(),
                         (repo / "design/route-tools/tokens.css").read_bytes())


if __name__ == "__main__":
    unittest.main()
