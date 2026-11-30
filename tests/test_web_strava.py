import sys
from pathlib import Path
import unittest
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from web import strava


def token_response(access="a1", refresh="r1", expires_at=2_000_000_000, status=200):
    response = Mock(status_code=status)
    response.json.return_value = {"access_token": access, "refresh_token": refresh, "expires_at": expires_at}
    return response


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.auth = strava.StravaAuth("123", "secret", session=self.session)

    def test_authorize_url_has_scope_redirect_and_state(self):
        url = self.auth.authorize_url("http://myserver:8001/strava/callback")
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["scope"], ["activity:read_all"])
        self.assertEqual(query["redirect_uri"], ["http://myserver:8001/strava/callback"])
        self.assertEqual(query["state"], [self.auth.state])

    def test_complete_rejects_wrong_state(self):
        self.auth.authorize_url("http://x/strava/callback")
        with self.assertRaises(strava.StravaError):
            self.auth.complete("code", "wrong")
        self.session.post.assert_not_called()
        self.assertFalse(self.auth.connected)

    def test_complete_stores_tokens(self):
        self.auth.authorize_url("http://x/strava/callback")
        self.session.post.return_value = token_response()
        self.auth.complete("code", self.auth.state)
        self.assertTrue(self.auth.connected)
        self.assertEqual(self.auth.access_token(now=1_000), "a1")

    def test_expired_token_is_refreshed_and_new_refresh_token_kept(self):
        self.auth.tokens = strava.Tokens("old", "r1", expires_at=1_000)
        self.session.post.return_value = token_response("a2", "r2", 9_000)
        self.assertEqual(self.auth.access_token(now=1_000), "a2")
        self.assertEqual(self.auth.tokens.refresh_token, "r2")
        self.assertEqual(self.session.post.call_args.kwargs["data"]["grant_type"], "refresh_token")

    def test_failed_refresh_disconnects(self):
        self.auth.tokens = strava.Tokens("old", "r1", expires_at=1_000)
        self.session.post.return_value = token_response(status=400)
        with self.assertRaises(strava.NotConnectedError):
            self.auth.access_token(now=1_000)
        self.assertFalse(self.auth.connected)


if __name__ == "__main__":
    unittest.main()
