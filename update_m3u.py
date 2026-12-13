
import urllib.request

SOURCES = [
    "https://iptv-org.github.io/iptv/countries/tr.m3u",
    "https://iptv-org.github.io/iptv/languages/tur.m3u",
    "https://iptv-org.github.io/iptv/categories/movies.m3u",
    "https://iptv-org.github.io/iptv/categories/classic.m3u",
]

OUTPUT_FILE = "playlist.m3u"

SINEMA_ANAHTAR_KELIMELER = (
    "sinema", "film", "movie", "movies", "cinema", "classic", "yesilcam", "yeşilçam", "trt 2"
)

def fetch_lines(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="ignore").splitlines()
    except Exception:
        return []

def is_alive(stream_url):
    for method in ("HEAD", "GET"):
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            if method == "GET":
                headers["Range"] = "bytes=0-1024"
            req = urllib.request.Request(stream_url, method=method, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status < 400:
                    return True
        except Exception:
            continue
    return False

def is_turkish_cinema(extinf_line, source_url):
    lower = extinf_line.lower()
    is_tr = (
        "countries/tr.m3u" in source_url
        or "languages/tur.m3u" in source_url
        or '.tr"' in lower
        or "türk" in lower
        or "turk" in lower
    )
    if not is_tr:
        return False
    if "categories/movies.m3u" in source_url or "categories/classic.m3u" in source_url:
        return True
    return any(k in lower for k in SINEMA_ANAHTAR_KELIMELER)

lines_out = ["#EXTM3U"]
seen_urls = set()

for src in SOURCES:
    lines = fetch_lines(src)
    for i, line in enumerate(lines):
        if line.startswith("#EXTINF") and i + 1 < len(lines):
            if not is_turkish_cinema(line, src):
                continue
            stream_url = lines[i + 1].strip()
            if stream_url.startswith("http") and stream_url not in seen_urls and is_alive(stream_url):
                seen_urls.add(stream_url)
                lines_out.append(line)
                lines_out.append(stream_url)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(lines_out) + "\n")
