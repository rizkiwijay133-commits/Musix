"""Katalog: YT Music (tidak resmi); cadangan Audius dan Jamendo (API resmi)."""
import json, os, urllib.error, urllib.parse, urllib.request

class CatalogError(Exception):
    pass

def _get(url, params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "MUSIX/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise CatalogError(f"Server menolak (HTTP {e.code})")
    except (OSError, ValueError) as e:
        raise CatalogError(f"Jaringan gagal: {getattr(e, 'reason', e)}")

def _audius(query):
    base = "https://api.audius.co/v1/tracks"
    auth = {"app_name": "MUSIX"}
    if os.getenv("AUDIUS_API_KEY"):
        auth["api_key"] = os.environ["AUDIUS_API_KEY"]
    out = []
    for t in _get(base + "/search", {"query": query, **auth}).get("data") or []:
        # lewati lagu terhapus / berbayar / terkunci
        if t.get("is_delete") or t.get("is_streamable") is False or t.get("is_stream_gated"):
            continue
        out.append({
            "id": "audius:" + t["id"], "title": t.get("title") or "?",
            "artist": (t.get("user") or {}).get("name") or "?",
            "album": (t.get("album_backlink") or {}).get("playlist_name") or "-",
            "duration": t.get("duration") or 0,
            "url": f"{base}/{t['id']}/stream?" + urllib.parse.urlencode(auth)})
    return out

def _jamendo(query, client_id):
    data = _get("https://api.jamendo.com/v3.0/tracks/", {
        "client_id": client_id, "format": "json", "limit": 20, "search": query})
    if data.get("headers", {}).get("status") != "success":
        raise CatalogError("Jamendo: " + data.get("headers", {}).get("error_message", "gagal"))
    return [{"id": "jamendo:" + t["id"], "title": t["name"], "artist": t["artist_name"],
             "album": t.get("album_name") or "-", "duration": int(t.get("duration") or 0),
             "url": t["audio"]} for t in data["results"] if t.get("audio")]

def _ytmusic(query):
    try:
        from ytmusicapi import YTMusic
    except ImportError:
        raise CatalogError("ytmusicapi belum terpasang: pip install ytmusicapi")
    try:
        items = YTMusic().search(query, filter="songs", limit=20)
    except Exception as e:   # pustaka tidak resmi, errornya beragam
        raise CatalogError(f"YT Music gagal: {e}")
    return [{"id": "yt:" + t["videoId"], "title": t.get("title") or "?",
             "artist": ", ".join(a["name"] for a in t.get("artists") or []) or "?",
             "album": (t.get("album") or {}).get("name") or "-",
             "duration": t.get("duration_seconds") or 0,
             "url": "https://music.youtube.com/watch?v=" + t["videoId"]}
            for t in items if t.get("videoId")]

def search(query):
    """Return (tracks, peringatan). Hanya hasil yang cocok dengan judul/artis."""
    warn = ""
    try:
        tracks = _ytmusic(query)
        if tracks:
            return tracks, ""
    except CatalogError as e:
        warn = str(e)
    sources = [lambda: _audius(query)]
    cid = os.getenv("JAMENDO_CLIENT_ID")
    if cid:
        sources.append(lambda: _jamendo(query, cid))
    found, errors = [], []
    for source in sources:
        try:
            found += source()
        except (CatalogError, KeyError, TypeError) as e:
            errors.append(str(e))
    if errors and not found:
        raise CatalogError("; ".join(errors))
    words = query.lower().split()
    score = lambda t: sum(w in f"{t['title']} {t['artist']}".lower() for w in words)
    found = sorted((t for t in found if score(t)), key=score, reverse=True)
    return found, "; ".join(filter(None, [warn, *errors]))
