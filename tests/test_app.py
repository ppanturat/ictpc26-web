"""Smoke tests for the ICTPC26 site. The Google Sheet request is always mocked."""

from __future__ import annotations

from unittest import mock

import pytest
import requests

import app as site

SAMPLE_SHEET = (
    "Team Name,Member 1 ID,Member 1 Program,Member 2 ID,Member 2 Program,Member 3 ID,Member 3 Program\n"
    "Zeta,6788123,ICT,6887456,DST,,\n"
    "alpha,u6688001,ICT,,,,\n"
)


def fake_response(text: str) -> mock.Mock:
    response = mock.Mock(text=text)
    response.raise_for_status.return_value = None
    return response


@pytest.fixture(autouse=True)
def reset_cache():
    site._teams_cache.update(teams=None, fetched_at=0.0)


@pytest.fixture
def sheet_url(monkeypatch):
    """Configure a (fake) live sheet; by default SHEET_URL is unset."""
    monkeypatch.setattr(site, "SHEET_URL", "https://sheet.example/pub?output=csv")


@pytest.fixture
def client():
    site.app.config["TESTING"] = True
    return site.app.test_client()


@pytest.mark.parametrize("path", ["/", "/about", "/rules", "/schedule", "/teams", "/scores"])
def test_every_page_returns_200(client, path, monkeypatch):
    monkeypatch.setattr(site, "SHEET_URL", "")
    with mock.patch("app.requests.get", side_effect=AssertionError("no network without SHEET_URL")):
        assert client.get(path).status_code == 200


def test_teams_page_uses_snapshot_when_sheet_url_is_unset(client, monkeypatch):
    monkeypatch.setattr(site, "SHEET_URL", "")
    with mock.patch("app.requests.get") as get:
        html = client.get("/teams").get_data(as_text=True)

    get.assert_not_called()
    assert f"{len(site.load_snapshot())} Teams" in html
    assert "xxx" in html


def test_teams_page_lists_sorted_teams_with_masked_ids(client, sheet_url):
    with mock.patch("app.requests.get", return_value=fake_response(SAMPLE_SHEET)) as get:
        html = client.get("/teams").get_data(as_text=True)

    assert get.call_args.kwargs["timeout"] == site.SHEET_TIMEOUT_SECONDS
    assert "2 Teams" in html
    assert html.index("alpha") < html.index("Zeta")  # sorted A-Z, case-insensitive
    assert "(DST, ICT)" in html  # mixed-program team
    assert "6788xxx, 6887xxx" in html and "6688xxx" in html
    assert "6788123" not in html and "6688001" not in html


def test_teams_page_falls_back_to_snapshot_then_shows_error(client, sheet_url, tmp_path):
    down = mock.patch("app.requests.get", side_effect=requests.ConnectionError("sheet unavailable"))

    with down:
        html = client.get("/teams").get_data(as_text=True)
    assert f"{len(site.load_snapshot())} Teams" in html  # served from static/data/teams.csv

    site._teams_cache.update(teams=None, fetched_at=0.0)
    with down, mock.patch.object(site, "SNAPSHOT_PATH", tmp_path / "missing.csv"):
        response = client.get("/teams")
    assert response.status_code == 200
    assert "couldn&#39;t be loaded" in response.get_data(as_text=True)
