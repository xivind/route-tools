import os
import sys
from datetime import datetime
from pathlib import Path
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests
from fastapi.testclient import TestClient
from test_transit import point, white_tiles
from test_web_strava import summary, token_response

from web import main, strava, wheel


def gpx_document(day):
    points = "".join(point(60 + i * 0.001, i * 60, 10, date=day) for i in range(11))
    return (f'<gpx version="1.1" creator="test"><trk><name>Trip</name>'
            f"<trkseg>{points}</trkseg></trk></gpx>").encode()


def list_page(items):
    response = Mock(status_code=200,
                    headers={"X-ReadRateLimit-Usage": "0,0", "X-ReadRateLimit-Limit": "100,1000"})
    response.json.return_value = items
    return response


def streams_response():
    response = Mock(status_code=200, headers={})
    response.json.return_value = {"latlng": {"data": [[60.0, 10.0], [60.01, 10.0]]},
                                  "time": {"data": [0, 600]},
                                  "altitude": {"data": [100.0, 110.0]}}
    return response


GPX_DAY1 = gpx_document("2026-05-01")
GPX_DAY2 = gpx_document("2026-05-02")


class AppTestCase(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("STRAVA_CLIENT_ID", None)
        os.environ.pop("STRAVA_CLIENT_SECRET", None)
        main.reset_state()
        self.client = TestClient(main.app)

    def tiles(self):
        return patch.object(wheel.load_generator().requests, "get", return_value=white_tiles())


class ShellTests(AppTestCase):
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
            main.state.auth.tokens = strava.Tokens("token", "refresh", expires_at=2_000_000_000)
            html = TestClient(main.app).get("/source/strava").text
        self.assertIn("Include commutes", html)
        self.assertIn("Fetch rides", html)

    def test_strava_tab_without_connection_offers_connect(self):
        with patch.dict(os.environ, {"STRAVA_CLIENT_ID": "123", "STRAVA_CLIENT_SECRET": "s"}):
            main.reset_state()
            html = TestClient(main.app).get("/source/strava").text
        self.assertIn("Connect to Strava to fetch your rides.", html)
        self.assertIn("/strava/connect", html)
        self.assertIn("connect-with-strava-orange@2x.png", html)

    def test_unknown_source_is_404(self):
        self.assertEqual(self.client.get("/source/ftp").status_code, 404)

    def test_strava_routes_are_404_without_setup(self):
        for url in ["/strava/connect", "/strava/callback", "/rides"]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.assertEqual(self.client.post("/strava/fetch", data={}).status_code, 404)

    def test_tokens_css_is_the_design_profile_copy(self):
        repo = Path(__file__).resolve().parents[1]
        self.assertEqual((repo / "src/web/static/tokens.css").read_bytes(),
                         (repo / "design/route-tools/tokens.css").read_bytes())


class GpxFlowTests(AppTestCase):
    def upload(self, *files):
        return self.client.post("/gpx", files=[("files", (name, data, "application/gpx+xml"))
                                               for name, data in files])

    def test_upload_lists_files_with_safe_names(self):
        html = self.upload(("Day 1.GPX", GPX_DAY1), ("Day 1.gpx", GPX_DAY2)).text
        self.assertIn("2 files", html)
        self.assertEqual(list(main.state.uploads), ["Day 1.gpx", "Day 1-2.gpx"])

    def test_non_gpx_upload_is_refused(self):
        html = self.upload(("notes.txt", b"hi")).text
        self.assertIn("Only .gpx files can be added: notes.txt", html)
        self.assertEqual(main.state.uploads, {})

    def test_generate_without_files_shows_inline_error(self):
        response = self.client.post("/generate", data={})
        self.assertEqual(response.headers["HX-Retarget"], "#side")
        self.assertIn("Add at least one GPX file.", response.text)

    def test_generate_png_end_to_end(self):
        self.upload(("a.gpx", GPX_DAY1), ("b.gpx", GPX_DAY2))
        with self.tiles():
            started = self.client.post("/generate", data={"output": "png"})
            self.assertIn('hx-get="/status"', started.text)
            self.assertIn('hx-swap-oob="true"', started.text)
            main.state.jobs.join()
        finished = self.client.get("/status").text
        self.assertIn("Wheel ready", finished)
        self.assertIn("Download PNG", finished)
        self.assertIn("Distance", finished)
        png = self.client.get("/result/activity_wheel.png?download=1")
        self.assertEqual(png.headers["content-type"], "image/png")
        self.assertIn('attachment; filename="activity_wheel.png"', png.headers["content-disposition"])

    def test_generate_html_serves_both_pages(self):
        self.upload(("a.gpx", GPX_DAY1))
        self.client.post("/generate", data={"output": "html"})
        main.state.jobs.join()
        self.client.get("/status")
        self.assertEqual(self.client.get("/result/activity_wheel_day.html").status_code, 200)
        self.assertEqual(self.client.get("/result/nope.html").status_code, 404)

    def test_broken_gpx_shows_banner_and_frees_job(self):
        self.upload(("broken.gpx", b"<gpx><trk>"))
        self.client.post("/generate", data={"output": "html"})
        main.state.jobs.join()
        html = self.client.get("/status").text
        self.assertIn("A GPX file could not be read", html)
        self.assertFalse(main.state.jobs.busy())

    def test_generate_while_busy_is_refused(self):
        self.upload(("a.gpx", GPX_DAY1))
        gate = threading.Event()
        main.state.jobs.start("fetch", "Fetching from Strava", lambda progress: gate.wait(5))
        response = self.client.post("/generate", data={})
        self.assertEqual(main.state.jobs.status.kind, "fetch")
        gate.set()
        main.state.jobs.join()
        self.assertEqual(response.status_code, 200)
        self.assertIn("Another job is running", response.text)
        self.assertIn('hx-get="/status"', response.text)

    def test_failed_map_download_keeps_view_and_offers_retry(self):
        self.upload(("a.gpx", GPX_DAY1))
        with patch.object(wheel.load_generator().requests, "get", side_effect=requests.ConnectionError()):
            self.client.post("/generate", data={"output": "png"})
            main.state.jobs.join()
        html = self.client.get("/status").text
        self.assertIn("Could not download the map", html)
        self.assertIn("Try again", html)


class StravaFlowTests(AppTestCase):
    def setUp(self):
        super().setUp()
        os.environ["STRAVA_CLIENT_ID"] = "123"
        os.environ["STRAVA_CLIENT_SECRET"] = "secret"
        main.reset_state()
        self.session = Mock()
        main.state.auth.session = self.session
        main.state.client.session = self.session

    def connect(self):
        main.state.auth.tokens = strava.Tokens("token", "refresh", expires_at=2_000_000_000)

    def test_connect_redirects_to_strava_with_callback(self):
        response = self.client.get("/strava/connect", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("redirect_uri=http%3A%2F%2Ftestserver%2Fstrava%2Fcallback",
                      response.headers["location"])

    def test_callback_connects_and_shows_toast(self):
        self.client.get("/strava/connect", follow_redirects=False)
        self.session.post.return_value = token_response()
        page = self.client.get(
            f"/strava/callback?code=abc&scope=read,activity:read_all&state={main.state.auth.state}").text
        self.assertIn("Connected to Strava", page)
        self.assertTrue(main.state.auth.connected)

    def test_denied_callback_shows_banner(self):
        page = self.client.get("/strava/callback?error=access_denied&state=x").text
        self.assertIn("Strava access was not given", page)

    def test_callback_without_activity_scope_shows_banner(self):
        self.client.get("/strava/connect", follow_redirects=False)
        self.session.post.return_value = token_response()
        page = self.client.get(f"/strava/callback?code=abc&scope=read&state={main.state.auth.state}").text
        self.assertIn("Strava access was not given", page)
        self.assertFalse(main.state.auth.connected)

    def test_fetch_validates_dates(self):
        self.connect()
        response = self.client.post("/strava/fetch", data={"from": "2026-07-06", "to": "2026-06-28"})
        self.assertIn("From date is after to date.", response.text)

    def test_fetch_without_connection_offers_connect(self):
        response = self.client.post("/strava/fetch", data={"from": "2026-06-28", "to": "2026-07-06"})
        self.assertIn("Not connected to Strava", response.text)
        self.assertIn("connect-with-strava-orange@2x.png", response.text)

    def test_fetch_lists_rides_then_generates_from_chosen(self):
        self.connect()
        self.session.get.side_effect = [list_page([summary(1, local="2026-06-30T09:00:00Z"),
                                                   summary(2, polyline="", sport_type="VirtualRide")]),
                                        streams_response()]
        self.client.post("/strava/fetch", data={"from": "2026-06-28", "to": "2026-07-06"})
        main.state.jobs.join()
        html = self.client.get("/status").text
        self.assertIn("Fetched 2 rides", html)
        self.assertIn('name="ride" value="1" form="wheel-form" checked', html)
        self.assertIn("No GPS track", html)
        self.assertIn("1 of 2 chosen · 52.3 km", html)
        self.assertIn("52.3 km", html)
        self.assertIn("var(--wheel-day-1)", html)
        self.assertIn("Make wheel from 1 ride", self.client.get("/").text)
        self.client.post("/generate", data={"output": "html", "ride": ["1"]})
        main.state.jobs.join()
        finished = self.client.get("/status").text
        self.assertIn("Wheel ready", finished)
        self.assertIn("Change rides", finished)
        self.assertEqual(main.state.chosen, {1})
        self.assertIn('name="ride" value="1" form="wheel-form" checked', self.client.get("/rides").text)
        self.client.get("/source/gpx")
        self.assertEqual(main.state.view, "result")

    def test_gpx_tab_hides_ride_list(self):
        self.connect()
        main.state.fetch = strava.FetchResult(rides=[strava.ride_from_summary(summary(1))], streams={})
        main.state.view = "rides"
        html = self.client.get("/source/gpx").text
        self.assertIn('hx-swap-oob="innerHTML"', html)
        self.assertIn("Your wheel appears here", html)
        self.assertEqual(main.state.view, "empty")

    def test_generate_without_chosen_rides(self):
        self.connect()
        main.state.source = "strava"
        main.state.fetch = strava.FetchResult(rides=[], streams={})
        response = self.client.post("/generate", data={})
        self.assertIn("Choose at least one ride.", response.text)

    def test_rate_limit_banner_names_the_time(self):
        error = strava.RateLimitError("limit", retry_at=datetime(2026, 7, 6, 14, 15).astimezone(), needed=64)
        banner = main.banner_for(error)
        self.assertEqual(banner["title"], "Not enough Strava requests left for 64 rides")
        self.assertIn("Try again at 14:15", banner["text"])


if __name__ == "__main__":
    unittest.main()
