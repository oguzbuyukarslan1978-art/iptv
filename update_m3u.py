import urllib.request

TURKISH_SOURCES = [
    "https://iptv-org.github.io/iptv/languages/tr.m3u",
    "https://iptv-org.github.io/iptv/countries/tr.m3u",
]

CATEGORY_SOURCES = [
    "https://iptv-org.github.io/iptv/categories/movies.m3u",
    "https://iptv-org.github.io/iptv/categories/sports.m3u",
]

OUTPUT_FILE = "playlist.m3u"

def fetch_lines(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="ignore").splitlines()
    except Exception:
        return []

def is_alive(stream_url):
    try:
        req = urllib.request.Request(stream_url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status < 400
    except Exception:
        return False

def is_turkish_entry(extinf_line):
    lower = extinf_line.lower()
    return '.tr"' in lower or "türk" in lower or "turk" in lower

lines_out = ["#EXTM3U"]
seen_urls = set()

def add_from_source(url, filter_turkish=False):
    lines = fetch_lines(url)
    for i, line in enumerate(lines):
        if line.startswith("#EXTINF") and i + 1 < len(lines):
            if filter_turkish and not is_turkish_entry(line):
                continue
            stream_url = lines[i + 1].strip()
            if stream_url.startswith("http") and stream_url not in seen_urls and is_alive(stream_url):
                seen_urls.add(stream_url)
                lines_out.append(line)
                lines_out.append(stream_url)

for src in TURKISH_SOURCES:
    add_from_source(src, filter_turkish=False)

for src in CATEGORY_SOURCES:
    add_from_source(src, filter_turkish=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(lines_out) + "\n")
                
  
