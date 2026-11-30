import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest
from starlette.requests import Request

from request_app.tmdb import TMDBClient, TMDBError


def poster(lang, path, average=0, count=0):
    return {"iso_639_1": lang, "file_path": path, "vote_average": average, "vote_count": count}


@pytest.mark.parametrize("original", ["ja", "ko", "pl", "en", "ar", "sw"])
def test_original_language_then_votes_then_stable_path(original):
    rows = [
        poster(None, "/neutral.jpg", 10), poster("de", "/de.jpg", 10),
        poster(original, "/z.jpg", 7, 5), poster(original, "/a.jpg", 7, 5),
        poster(original, "/b.jpg", 7, 4), poster(original, "/c.jpg", 6, 20),
        poster(original, None, 10, 10),
    ]
    for candidates in (rows, rows[::-1]):
        assert TMDBClient._choose_poster(candidates, original) == "/a.jpg"


@pytest.mark.parametrize("rows,expected", [
    ([poster("ko", "/ko.jpg", 9), poster(None, "/n.jpg", 1)], "/n.jpg"),
    ([poster("ko", "/ko.jpg", 9, 3), poster("fr", "/fr.jpg", 9, 4)], "/fr.jpg"),
    ([], None), ([poster("ja", "")], None),
])
def test_fallback_groups(rows, expected):
    assert TMDBClient._choose_poster(rows, "ja") == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("language", ["en", "pl"])
@pytest.mark.parametrize("with_candidates", [True, False])
@pytest.mark.parametrize("polish_default", ["/pl-PL.jpg", None])
async def test_search_localizes_metadata_and_uses_canonical_poster(tmp_path, language, with_candidates, polish_default):
    calls = []

    def respond(request):
        path = request.url.path
        params = request.url.params
        calls.append(path)
        if path.endswith("/images"):
            assert not params
            return httpx.Response(200, json={"posters": [poster("ja", "/jp.jpg")] if with_candidates else []})
        locale = params["language"]
        item = {"title": locale, "id": 1, "media_type": "movie", "original_language": "ja",
                "poster_path": polish_default if locale == "pl-PL" else "/en-US.jpg"}
        if path.endswith("/search/multi"):
            return httpx.Response(200, json={"results": [item], "total_pages": 1})
        item["credits"] = {"cast": [{"name": locale}]}
        return httpx.Response(200, json=item)

    client = TMDBClient("fixture", tmp_path, transport=httpx.MockTransport(respond))
    item, = (await client.search("title", language))["items"]
    locale = "pl-PL" if language == "pl" else "en-US"
    assert item[f"title_{language}"] == locale and item["actors"] == [locale]
    assert item["poster_url"].endswith("/jp.jpg" if with_candidates else "/en-US.jpg")
    assert len(calls) == 3 + (language == "pl" and not with_candidates)


@pytest.mark.asyncio
async def test_series_uses_shared_cache_and_only_requests_season_for_missing_dates(tmp_path):
    calls = []

    def respond(request):
        path = request.url.path
        calls.append(path)
        if path.endswith("/images"):
            assert path == "/3/tv/42/images" and not request.url.params
            return httpx.Response(200, json={"posters": [poster("fr", "/series.jpg")]})
        if request.url.host == "image.tmdb.org":
            assert path.endswith("/series.jpg") and "authorization" not in request.headers
            return httpx.Response(200, content=b"series", headers={"content-type": "image/jpeg"})
        if "/season/" in path:
            assert path.endswith("/season/2")
            return httpx.Response(200, json={"episodes": [{"air_date": "2025-01-01"}], "poster_path": "/s2.jpg"})
        assert path == "/3/tv/42" and "images" not in request.url.params.get("append_to_response", "")
        return httpx.Response(200, json={"original_language": "fr", "seasons": [
            {"season_number": 1, "air_date": "2024-01-01", "poster_path": "/s1.jpg"},
            {"season_number": 2, "poster_path": "/s2.jpg"}]})

    client = TMDBClient("fixture", tmp_path, transport=httpx.MockTransport(respond))
    filenames = []
    for season in (1, 2):
        media = await client.media_for_request("tv", 42, season)
        assert media.release_year == 2023 + season
        filenames.append(await client.cache_poster("tv", 42, {"original_language": media.original_language}))
    assert filenames[0] == filenames[1]
    assert len(calls) == 4 + 1 + 2 + 1  # localized details, missing date, image lists, CDN


@pytest.mark.asyncio
async def test_cache_coalesces_downloads_and_changes_url_only_after_success(tmp_path, monkeypatch):
    path = "/first.jpg"
    downloads = []
    previous = tmp_path / "movie-7.jpg"
    previous.write_bytes(b"legacy")

    async def respond(request):
        if request.url.path.endswith("/images"):
            return httpx.Response(200, json={"posters": [poster("ja", path)]})
        downloads.append(request.url.path)
        await asyncio.sleep(0)
        assert not any(p for p in tmp_path.glob("*.jpg") if p.stat().st_size == 0)
        return httpx.Response(200, content=path.encode(), headers={"content-type": "image/jpeg"})

    client = TMDBClient("fixture", tmp_path, transport=httpx.MockTransport(respond))
    def fetch():
        return client.cache_poster("movie", 7, {"original_language": "ja"})

    first, same = await asyncio.gather(fetch(), fetch())
    assert first == same and len(downloads) == 1
    path = "/second.jpg"
    second = await fetch()
    assert second != first and (tmp_path / second).read_bytes() == b"/second.jpg"
    path = "/third.jpg"
    def fail_publish(temp, target):
        assert temp != target and not target.exists()
        raise OSError("write failed")

    monkeypatch.setattr("request_app.tmdb.os.replace", fail_publish)
    with pytest.raises(TMDBError):
        await fetch()
    assert previous.read_bytes() == b"legacy"
    assert (tmp_path / first).read_bytes() == b"/first.jpg"
    assert set(tmp_path.iterdir()) == {previous, tmp_path / first, tmp_path / second}


@pytest.mark.asyncio
@pytest.mark.parametrize("candidate,mime,payload", [
    ("/../x.jpg", "image/jpeg", b"x"), ("/a.svg", "image/svg+xml", b"x"),
    ("/a.jpg", "text/html", b"x"), ("/a.jpg", "image/jpeg", b""),
    ("/a.jpg", "image/jpeg", b"oversized"),
])
async def test_failed_download_never_publishes_file(tmp_path, candidate, mime, payload):
    def respond(request):
        if request.url.path.endswith("/images"):
            return httpx.Response(200, json={"posters": []})
        return httpx.Response(200, headers={"content-type": mime}, content=payload)
    client = TMDBClient("fixture", tmp_path, poster_max_bytes=4, transport=httpx.MockTransport(respond))
    with pytest.raises(TMDBError):
        await client.cache_poster("movie", 1, {"original_language": "en", "poster_path": candidate})
    assert not list(tmp_path.iterdir())
    assert await client.cache_poster("movie", 1, {"original_language": "en", "poster_path": None}) is None


@pytest.mark.asyncio
async def test_refresh_keeps_previous_reference_on_tmdb_error(monkeypatch):
    from request_app import main

    monkeypatch.setattr(main.repo, "poster_target", lambda _: {"media_type": "tv", "tmdb_id": 42, "original_language": "ja"})
    monkeypatch.setattr(main.tmdb, "cache_poster", AsyncMock(side_effect=TMDBError("internal detail")))
    monkeypatch.setattr(main.repo, "update_title_poster", lambda *_: pytest.fail("changed on failure"))
    request = Request({"type": "http", "headers": [(b"x-csrf-token", b"fixture")]})
    with pytest.raises(TMDBError, match="^Nie udało się zapisać okładki z TMDB[.]$"):
        await main.api_refresh_poster(3, request, admin={"id": 3, "csrf_token": "fixture"})


@pytest.mark.asyncio
@pytest.mark.parametrize("language,message", [
    ("pl", "Brak plakatu w TMDB. Zachowano dotychczasowy stan."),
    ("en", "No poster is available on TMDB. The request artwork is unchanged."),
])
async def test_empty_refresh_preserves_all_seasons(monkeypatch, language, message):
    from request_app import main

    monkeypatch.setattr(main.repo, "poster_target", lambda _: {"media_type": "tv", "tmdb_id": 42, "original_language": "ja"})
    monkeypatch.setattr(main.tmdb, "cache_poster", AsyncMock(return_value=None))
    monkeypatch.setattr(main.repo, "update_title_poster", lambda *_: pytest.fail("overwrote season posters"))
    request = Request({"type": "http", "headers": [(b"x-csrf-token", b"fixture")]})
    request.state.language = language
    result = await main.api_refresh_poster(3, request, admin={"id": 3, "csrf_token": "fixture"})
    assert result == {"ok": False, "message": message}
