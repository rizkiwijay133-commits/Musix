"""Lirik tersinkron dari LRCLIB (lrclib.net, tanpa key)."""
import re
from .catalog import CatalogError, _get

def parse(lrc):
    out = []
    for line in lrc.splitlines():
        stamps = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", line)
        text = re.sub(r"\[[^\]]*\]", "", line).strip()
        out += [(int(m) * 60 + float(s), text) for m, s in stamps]
    return sorted(out)

def fetch(track):
    """Return (baris [(detik, teks)], tersinkron)."""
    title = re.sub(r"\s*[(\[].*?[)\]]", "", track["title"]) or track["title"]
    try:
        hits = _get("https://lrclib.net/api/search", {
            "track_name": title, "artist_name": track["artist"].split(",")[0]})
    except CatalogError:
        return None
    dur = track["duration"]
    hits = sorted(hits, key=lambda h: abs((h.get("duration") or 0) - dur))
    for h in hits:
        # selisih durasi besar = versi lain, liriknya akan meleset
        if h.get("syncedLyrics") and (not dur or abs((h.get("duration") or 0) - dur) <= 4):
            return parse(h["syncedLyrics"]), True
    for h in hits:
        if h.get("plainLyrics"):
            return [(0, x) for x in h["plainLyrics"].splitlines()], False
    return [], False
