import urllib.request

SOURCES = [
    
][https://iptv-org.github.io/iptv/languages/tur.m3u](https://iptv-org.github.io/iptv/languages/tur.m3u)
OUTPUT_FILE = "playlist.m3u"

def fetch_lines(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="ignore").splitlines()

def is_alive(stream_url):
    try:
        req = urllib.request.Request(stream_url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status < 400
    except Exception:
        return False

lines_out = ["#EXTM3U"]
for src in SOURCES:
    lines = fetch_lines(src)
    for i, line in enumerate(lines):
        if line.startswith("#EXTINF") and i + 1 < len(lines):
            stream_url = lines[i + 1].strip()
            if stream_url.startswith("http") and is_alive(stream_url):
                lines_out.append(line)
                lines_out.append(stream_url)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(lines_out) + "\n")
  
