"""Strava sign-in and token handling. Tokens live in memory only, never on disk."""
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlencode

import requests

AUTHORIZE_URL = "https://www.strava.com/oauth/authorize"
TOKEN_URL = "https://www.strava.com/oauth/token"
API_URL = "https://www.strava.com/api/v3"
SCOPE = "activity:read_all"


class StravaError(Exception):
    """Raised for anything the user should see as a Strava problem."""


class NotConnectedError(StravaError):
    pass


@dataclass
class Tokens:
    access_token: str
    refresh_token: str
    expires_at: int


class StravaAuth:
    def __init__(self, client_id, client_secret, session=requests):
        self.client_id = client_id
        self.client_secret = client_secret
        self.session = session
        self.state = None
        self.tokens = None

    @property
    def connected(self):
        return self.tokens is not None

    def authorize_url(self, redirect_uri):
        self.state = secrets.token_urlsafe(16)
        query = urlencode({
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "approval_prompt": "auto",
            "scope": SCOPE,
            "state": self.state,
        })
        return f"{AUTHORIZE_URL}?{query}"

    def complete(self, code, state):
        stored = self.state
        self.state = None
        if not stored or state != stored:
            raise StravaError("Strava sign-in could not be checked. Connect again.")
        try:
            response = self.session.post(TOKEN_URL, data={
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "code": code,
                "grant_type": "authorization_code",
            }, timeout=15)
        except requests.RequestException as exc:
            raise StravaError("Strava sign-in failed. Connect again.") from exc
        if response.status_code != 200:
            raise StravaError("Strava sign-in failed. Connect again.")
        self.tokens = self._tokens(response.json())

    def access_token(self, now=None):
        if self.tokens is None:
            raise NotConnectedError("Not connected to Strava.")
        now = time.time() if now is None else now
        if self.tokens.expires_at - 60 <= now:
            self._refresh()
        return self.tokens.access_token

    def disconnect(self):
        self.tokens = None

    def _refresh(self):
        try:
            response = self.session.post(TOKEN_URL, data={
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "refresh_token": self.tokens.refresh_token,
                "grant_type": "refresh_token",
            }, timeout=15)
        except requests.RequestException as exc:
            self.tokens = None
            raise NotConnectedError("Strava did not accept the renewed sign-in.") from exc
        if response.status_code != 200:
            self.tokens = None
            raise NotConnectedError("Strava did not accept the renewed sign-in.")
        self.tokens = self._tokens(response.json())

    @staticmethod
    def _tokens(payload):
        return Tokens(payload["access_token"], payload["refresh_token"], payload["expires_at"])
