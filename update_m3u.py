```python
#!/usr/bin/env python3
"""
Mevcut GitHub deponuzdaki update_m3u.py ile tam uyumlu:
Yalnızca çalışan (canlı) Türkiye Ulusal ve Sinema kanallarını
playlist.m3u dosyasına yazar.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import re
import urllib.request
from pathlib import Path

TURKISH_SOURCES = [
    "https://iptv-org.github.io/iptv/countries/tr.m3u",
    "https://iptv-org.github.io/iptv/languages/tr.m3u",
]

MOVIE_SOURCES = [
    "https://iptv-org.github.io/iptv/categories/movies.m3u",
]

OUTPUT_FILE = Path("playlist.m3u")

# True yaparsanız tüm Türkçe/Türkiye kanallarını alır;
# False bırakırsanız yalnızca aşağıdaki ulusal kanalları seçer.
ALL_TR_CHANNELS = False

# [Geo-blocked] veya [Not 24/7] etiketli kanalları hariç tut
EXCLUDE_RESTRICTED = True

# Çalışmayan (offline) yayınları ayıklamak için True bırakın
CHECK_ALIVE = True

# Sinema kategorisinde maksimum kanal sayısı (0 = tümünü al)
MAX_MOVIE_CHANNELS = 100

ULUSAL_KEYWORDS = [
    "trt 1", "trt 2", "trt haber", "trt spor", "trt belgesel",
    "trt cocuk", "trt çocuk", "trt muzik", "trt müzik", "trt turk", "trt türk",
    "atv", "a2", "kanal d", "show tv", "star tv", "tv8", "now", "fox",
    "kanal 7", "beyaz tv", "360", "tv4", "tlc", "dmax", "teve2",
    "haberturk", "habertürk", "ntv", "cnn turk", "cnn türk", "halk tv",
    "sozcu", "sözcü", "tele1", "ulke tv", "ülke tv", "a haber", "tgrt haber",
    "tv100", "krt", "flash", "benguturk", "bengütürk", "cartoon network",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; IPTV-Playlist-Builder/1.0)"
}


def fetch_text(url: str) -> str:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def parse_m3u(content: str) -> list[dict]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    channels = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF:"):
            extinf = lines[i]
            extra = []
            i += 1
            while i < len(lines) and lines[i].startswith("#"):
                extra.append(lines[i])
                i += 1
            if i < len(lines):
                url = lines[i]
                name = extinf.split(",", 1)[-1].strip() if "," in extinf else "Bilinmeyen"
                channels.append({
                    "extinf": extinf,
                    "extra": extra,
                    "url": url,
                    "name": name,
                })
        i += 1
    return channels


def set_group(extinf: str, group_name: str) -> str:
    if 'group-title="' in extinf:
        return re.sub(r'group-title="[^"]*"', f'group-title="{group_name}"', extinf)
    if "," in extinf:
        left, right = extinf.split(",", 1)
        return f'{left} group-title="{group_name}",{right}'
    return extinf


def is_allowed(channel: dict) -> bool:
    if not EXCLUDE_RESTRICTED:
        return True
    name_low = channel["name"].lower()
    return "[geo-blocked]" not in name_low and "[not 24/7]" not in name_low


def is_ulusal(channel: dict) -> bool:
    if ALL_TR_CHANNELS:
        return True
    name_low = channel["name"].lower()
    return any(kw in name_low for kw in ULUSAL_KEYWORDS)


def is_alive(stream_url: str) -> bool:
    try:
        req = urllib.request.Request(stream_url, headers=HEADERS, method="GET")
        with urllib.request.urlopen(req, timeout=6) as resp:
            return 200 <= resp.status < 400
    except Exception:
        return False


def filter_alive(channels: list[dict]) -> list[dict]:
    if not CHECK_ALIVE or not channels:
        return channels
    alive_urls = set()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = {pool.submit(is_alive, ch["url"]): ch["url"] for ch in channels}
        for fut in as_completed(futures):
            url = futures[fut]
            if fut.result():
                alive_urls.add(url)
    return [ch for ch in channels if ch["url"] in alive_urls]


def main() -> None:
    seen_urls = set()
    ulusal_candidates = []
    sinema_candidates = []

    for src in TURKISH_SOURCES:
        for ch in parse_m3u(fetch_text(src)):
            if ch["url"] in seen_urls or not is_allowed(ch):
                continue
            if 'group-title="Movies"' in ch["extinf"]:
                ch["extinf"] = set_group(ch["extinf"], "Sinema")
                sinema_candidates.append(ch)
                seen_urls.add(ch["url"])
            elif is_ulusal(ch):
                ch["extinf"] = set_group(ch["extinf"], "Ulusal")
                ulusal_candidates.append(ch)
                seen_urls.add(ch["url"])

    for src in MOVIE_SOURCES:
        for ch in parse_m3u(fetch_text(src)):
            if ch["url"] in seen_urls or not is_allowed(ch):
                continue
            ch["extinf"] = set_group(ch["extinf"], "Sinema")
            sinema_candidates.append(ch)
            seen_urls.add(ch["url"])

    if MAX_MOVIE_CHANNELS > 0:
        sinema_candidates = sinema_candidates[: MAX_MOVIE_CHANNELS * 2]

    ulusal_live = filter_alive(ulusal_candidates)
    sinema_live = filter_alive(sinema_candidates)
    if MAX_MOVIE_CHANNELS > 0:
        sinema_live = sinema_live[:MAX_MOVIE_CHANNELS]

    final_channels = ulusal_live + sinema_live
    out_lines = ["#EXTM3U"]
    for ch in final_channels:
        out_lines.append(ch["extinf"])
        out_lines.extend(ch["extra"])
        out_lines.append(ch["url"])

    OUTPUT_FILE.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"Tamamlandı: {len(ulusal_live)} Ulusal + {len(sinema_live)} Sinema kanalı '{OUTPUT_FILE}' dosyasına yazıldı.")


if __name__ == "__main__":
    main()
```

  
