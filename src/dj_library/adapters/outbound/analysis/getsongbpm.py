"""GetSongBPM.com track analysis client (title/artist metadata lookup)."""

from __future__ import annotations

import logging
import re

import httpx

from dj_library.application.models import ExternalTrackAnalysisResult
from dj_library.application.services.pitch_notation import parse_camelot, pitch_name_to_index

logger = logging.getLogger(__name__)

_FEATURING_RE = re.compile(r"\s*[\(\[](feat\.?|ft\.?|featuring)[^\)\]]*[\)\]]", re.IGNORECASE)
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def _normalize_text(value: str | None) -> str:
    if not value:
        return ""
    cleaned = _FEATURING_RE.sub("", value)
    return _NON_ALNUM_RE.sub("", cleaned.lower())


def _parse_tempo(value: object) -> float | None:
    if value is None:
        return None
    try:
        tempo = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    if 40 <= tempo <= 220:
        return tempo
    return None


def _parse_key_fields(item: dict) -> tuple[str | None, str | None]:
    camelot = item.get("camelot")
    if isinstance(camelot, str) and parse_camelot(camelot):
        return camelot.upper(), item.get("key_of") or item.get("key")

    key_of = item.get("key_of") or item.get("key")
    if not isinstance(key_of, str) or not key_of.strip():
        return None, None

    key_text = key_of.strip()
    parsed_camelot = parse_camelot(key_text)
    if parsed_camelot:
        number, letter = parsed_camelot
        return f"{number}{letter}", key_text

    lowered = key_text.lower()
    mode: str | None = None
    if " minor" in lowered:
        mode = "minor"
        pitch_part = key_text.split()[0]
    elif " major" in lowered:
        mode = "major"
        pitch_part = key_text.split()[0]
    elif lowered.endswith("m") and len(key_text) > 1:
        mode = "minor"
        pitch_part = key_text[:-1]
    else:
        pitch_part = key_text.split()[0]

    key_index = pitch_name_to_index(pitch_part.replace("♯", "#").replace("♭", "b"))
    if key_index is None:
        return None, key_text

    from dj_library.application.services.pitch_notation import spotify_pitch_to_camelot, spotify_pitch_to_name

    mode_int = 0 if mode == "minor" else 1 if mode == "major" else None
    camelot_code = spotify_pitch_to_camelot(key_index, mode_int)
    key_name = spotify_pitch_to_name(key_index, mode_int) or key_text
    return camelot_code, key_name


def normalize_getsongbpm_payload(item: dict) -> dict | None:
    tempo = _parse_tempo(item.get("tempo"))
    camelot, key_name = _parse_key_fields(item)
    if tempo is None and not camelot:
        return None
    return {
        "provider": "getsongbpm",
        "tempo": tempo,
        "camelot": camelot,
        "key_name": key_name,
        "getsongbpm_id": item.get("song_id") or item.get("id"),
    }


class GetSongBPMClient:
    """Lookup BPM/key from GetSongBPM by song title and artist."""

    BASE_URL = "https://api.getsongbpm.com"
    PROVIDER = "getsongbpm"

    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("GetSongBPM API key is required")
        self._api_key = api_key

    def _get(self, path: str, params: dict[str, str]) -> httpx.Response | None:
        query = dict(params)
        query["api_key"] = self._api_key
        try:
            response = httpx.get(f"{self.BASE_URL}{path}", params=query, timeout=25.0)
        except httpx.HTTPError as exc:
            logger.warning("GetSongBPM request failed: %s", exc)
            return None
        return response

    def _search_items(self, search_type: str, lookup: str) -> list[dict]:
        response = self._get("/search/", {"type": search_type, "lookup": lookup, "limit": "20"})
        if response is None:
            return []
        if response.status_code >= 400:
            logger.warning("GetSongBPM search failed (%s): %s", response.status_code, response.text[:200])
            return []
        try:
            payload = response.json()
        except ValueError:
            return []
        search = payload.get("search")
        if isinstance(search, dict):
            if search.get("error"):
                return []
            return [search]
        if isinstance(search, list):
            return [item for item in search if isinstance(item, dict)]
        return []

    def _song_item(self, song_id: str) -> dict | None:
        response = self._get("/song/", {"id": song_id})
        if response is None or response.status_code >= 400:
            return None
        try:
            payload = response.json()
        except ValueError:
            return None
        song = payload.get("song")
        return song if isinstance(song, dict) else None

    def _artist_name(self, item: dict) -> str | None:
        if isinstance(item.get("name"), str):
            return item["name"]
        artist = item.get("artist")
        if isinstance(artist, dict) and isinstance(artist.get("name"), str):
            return artist["name"]
        artists = item.get("artist")
        if isinstance(artists, list) and artists:
            first = artists[0]
            if isinstance(first, dict) and isinstance(first.get("name"), str):
                return first["name"]
            if isinstance(first, str):
                return first
        return None

    def _song_title(self, item: dict) -> str | None:
        for key in ("song_title", "title"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value
        return None

    def _score_match(self, item: dict, title: str, artist: str | None) -> int:
        item_title = self._song_title(item)
        item_artist = self._artist_name(item)
        if not item_title:
            return -1

        title_score = 0
        norm_title = _normalize_text(title)
        norm_item_title = _normalize_text(item_title)
        if norm_title == norm_item_title:
            title_score = 3
        elif norm_title in norm_item_title or norm_item_title in norm_title:
            title_score = 2
        elif norm_title[:12] and norm_title[:12] in norm_item_title:
            title_score = 1
        else:
            return -1

        if not artist or not item_artist:
            return title_score

        norm_artist = _normalize_text(artist)
        norm_item_artist = _normalize_text(item_artist)
        if norm_artist == norm_item_artist:
            return title_score + 3
        if norm_artist in norm_item_artist or norm_item_artist in norm_artist:
            return title_score + 2
        # Allow first artist when Spotify lists "A, B"
        first_artist = _normalize_text(artist.split(",")[0])
        if first_artist and (first_artist in norm_item_artist or norm_item_artist in first_artist):
            return title_score + 1
        return -1

    def _pick_best_match(self, items: list[dict], title: str, artist: str | None) -> dict | None:
        best_item: dict | None = None
        best_score = -1
        for item in items:
            score = self._score_match(item, title, artist)
            if score > best_score:
                best_score = score
                best_item = item
        return best_item if best_score >= 0 else None

    def _result_from_item(self, item: dict) -> ExternalTrackAnalysisResult:
        normalized = normalize_getsongbpm_payload(item)
        if normalized:
            return ExternalTrackAnalysisResult.success(normalized, provider=self.PROVIDER)
        song_id = item.get("song_id") or item.get("id")
        if isinstance(song_id, str) and song_id:
            song = self._song_item(song_id)
            if song:
                normalized = normalize_getsongbpm_payload(song)
                if normalized:
                    return ExternalTrackAnalysisResult.success(normalized, provider=self.PROVIDER)
        return ExternalTrackAnalysisResult.failure(
            "GetSongBPM match has no tempo or key",
            provider=self.PROVIDER,
        )

    def analyze_by_metadata(self, title: str, artist: str | None = None) -> ExternalTrackAnalysisResult:
        if not title or not title.strip():
            return ExternalTrackAnalysisResult.failure(
                "title is required for GetSongBPM lookup",
                provider=self.PROVIDER,
            )

        lookups: list[tuple[str, str]] = []
        if artist:
            lookups.append(("both", f"{artist} {title}"))
            lookups.append(("both", f"{title} {artist}"))
        lookups.append(("song", title))

        seen: set[str] = set()
        for search_type, lookup in lookups:
            if lookup in seen:
                continue
            seen.add(lookup)
            items = self._search_items(search_type, lookup)
            match = self._pick_best_match(items, title, artist)
            if match:
                result = self._result_from_item(match)
                if result.ok:
                    return result

        return ExternalTrackAnalysisResult.failure(
            f"no GetSongBPM match for {title}" + (f" by {artist}" if artist else ""),
            provider=self.PROVIDER,
        )

    def analyze_spotify_track(self, spotify_id: str) -> ExternalTrackAnalysisResult:
        return ExternalTrackAnalysisResult.failure(
            "GetSongBPM requires title/artist (not Spotify ID alone)",
            provider=self.PROVIDER,
        )

    def analyze_by_isrc(self, isrc: str) -> ExternalTrackAnalysisResult:
        return ExternalTrackAnalysisResult.failure(
            "GetSongBPM does not support ISRC lookup",
            provider=self.PROVIDER,
        )
