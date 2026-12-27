"""No test may reach the network or read the real token. A test that forgets its stand-in fails here: it cannot
be billed."""

import pytest
import requests
from lisan import cloudflare


@pytest.fixture(autouse=True)
def no_network_and_no_token(monkeypatch):
    def refuse(self, method, url, *args, **kwargs):
        raise AssertionError(f"a test reached for the network: {method} {url}")

    monkeypatch.delenv(cloudflare.TOKEN_VARIABLE, raising=False)
    # a made-up id: no test names a real account
    monkeypatch.setenv(cloudflare.ACCOUNT_VARIABLE, "0123456789abcdef0123456789abcdef")
    monkeypatch.setattr(requests.sessions.Session, "request", refuse)
