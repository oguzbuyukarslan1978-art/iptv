#!/usr/bin/env python3
from __future__ import annotations

import concurrent.futures
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field

SOURCE_URL = "https://iptv-org.github.io/iptv/countries/tr.m3u"
OUTPUT_FILE = "playlist.m3u"
REQUEST_TIMEOUT = 7
MAX_WORKERS = 20
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

CATEGORY_ORDER = ["Ulusal", "Haber", "Spor", "Müzik", "Yeşilçam"]

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Yeşilçam": [
        "yeşilçam", "yesilcam", "nostalji", "türk sineması", "turk sinemasi",
        "sinema", "film", "classic", "retro",
    ],
    "Spor": [
        "spor", "sport", "sports", "trt spor", "a spor", "tjk", "fb tv",
        "fbtv", "gs tv", "gstv", "bjk", "ht spor", "bein sports haber",
        "tivibu spor", "s sport", "eurosport", "nba",
    ],
    "Müzik": [
        "müzik", "muzik", "music", "kral", "power", "nr1", "number 1",
        "number1", "dream", "tatlıses", "tatlises", "damar", "türkü",
        "turku", "arabesk", "akustik", "pop", "fm tv", "radyo", "slow",
    ],
    "Haber": [
        "haber", "news", "ntv", "cnn", "habertürk", "haberturk", "halk tv",
        "sözcü", "sozcu", "tele1", "tele 1", "tgrt haber", "24 tv", "kanal 24",
        "ülke", "ulke", "tv100", "tv 100", "haber global", "bloomberg",
        "apara", "ekotürk", "ekoturk", "krt", "bengü", "bengu", "akit tv",
        "tvnet", "flash haber", "cnbc", "ekonomi", "tbmm",
    ],
    "Ulusal": [
        "general", "entertainment", "culture", "documentary", "trt 1",
        "trt1", "trt 2", "trt2", "trt türk", "trt turk", "trt belgesel",
        "trt avaz", "trt çocuk", "atv", "a2", "show tv", "star tv",
        "kanal d", "kanal 7", "now", "fox", "tv8", "tv 8", "tv8.5",
        "beyaz tv", "teve2", "360", "tlc", "dmax", "cine5", "ulusal",
    ],
}


@dataclass
class Channel:
    extinf: str
    name: str
    url: str
    orig_group: str = ""
    vlc_opts: list[str] = field(default_factory=list)
    user_agent: str = DEFAULT_USER_AGENT
    referer: str = ""
    category: str = "Ulusal"


CUSTOM_CHANNELS: list[Channel] = [
    Channel(
        extinf='#EXTINF:-1 tvg-id="ATV.tr" tvg-logo="https://i.imgur.com/HyVUwFC.png" group-title="Ulusal",ATV',
        name="ATV",
        url="https://rnttwmjcin.turknet.ercdn.net/lcpmvefbyo/atv/atv_720p.m3u8",
        vlc_opts=[f"#EXTVLCOPT:http-user-agent={DEFAULT_USER_AGENT}"],
        user_agent=DEFAULT_USER_AGENT,
        category="Ulusal",
    ),
    Channel(
        extinf='#EXTINF:-1 tvg-id="NOWTV.tr" tvg-logo="https://i.imgur.com/5EYjWK7.png" group-title="Ulusal",NOW TV',
        name="NOW TV",
        url="https://uycyyuuzyh.turknet.ercdn.net/nphindgytw/nowtv/nowtv_720p.m3u8",
        vlc_opts=[f"#EXTVLCOPT:http-user-agent={DEFAULT_USER_AGENT}"],
        user_agent=DEFAULT_USER_AGENT,
        category="Ulusal",
    ),
]


def fetch_source(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_m3u(content: str) -> list[Channel]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    channels: list[Channel] = []
    current_extinf: str | None = None
    current_vlc_opts: list[str] = []

    for line in lines:
        if line.startswith("#EXTM3U"):
            continue
        if line.startswith("#EXTINF:"):
            current_extinf = line
            current_vlc_opts = []
        elif line.startswith("#EXTVLCOPT:"):
            if current_extinf is not None:
                current_vlc_opts.append(line)
        elif line.startswith("#"):
            continue
        elif current_extinf is not None:
            name = current_extinf.rsplit(",", 1)[-1].strip()
            group_match = re.search(r'group-title="([^"]*)"', current_extinf)
            orig_group = group_match.group(1) if group_match else ""

            ua = DEFAULT_USER_AGENT
            ref = ""
            for opt in current_vlc_opts:
                low = opt.lower()
                if low.startswith("#extvlcopt:http-user-agent="):
                    ua = opt.split("=", 1)[1].strip()
                elif low.startswith("#extvlcopt:http-referrer="):
                    ref = opt.split("=", 1)[1].strip()

            ua_match = re.search(r'http-user-agent="([^"]*)"', current_extinf)
            if ua_match:
                ua = ua_match.group(1)

            channels.append(
                Channel(
                    extinf=current_extinf,
                    name=name,
                    url=line,
                    orig_group=orig_group,
                    vlc_opts=current_vlc_opts,
                    user_agent=ua,
                    referer=ref,
                )
            )
            current_extinf = None
            current_vlc_opts = []

    return channels


def assign_category(ch: Channel) -> str:
    haystack = f"{ch.name} {ch.orig_group}".lower()
    for category in ["Yeşilçam", "Spor", "Müzik", "Haber", "Ulusal"]:
        if any(kw in haystack for kw in CATEGORY_KEYWORDS[category]):
            return category
    return "Ulusal"


def check_stream(ch: Channel) -> tuple[Channel, bool]:
    if not ch.url.startswith(("http://", "https://")):
        return ch, False

    headers = {"User-Agent": ch.user_agent, "Accept": "*/*"}
    if ch.referer:
        headers["Referer"] = ch.referer

    req = urllib.request.Request(ch.url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status not in (200, 206):
                return ch, False
            chunk = resp.read(512).decode("utf-8", errors="ignore")
            if ".m3u8" in ch.url.lower() and "#EXTM3U" not in chunk:
                return ch, False
            return ch, True
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        return ch, False


def set_group_title(extinf: str, category: str) -> str:
    if re.search(r'group-title="[^"]*"', extinf):
        return re.sub(r'group-title="[^"]*"', f'group-title="{category}"', extinf, count=1)
    prefix, sep, name = extinf.rpartition(",")
    if sep:
        return f'{prefix} group-title="{category}",{name}'
    return f'{extinf} group-title="{category}"'


def build_m3u(channels: list[Channel]) -> str:
    lines = ["#EXTM3U"]
    seen_urls: set[str] = set()
    order_map = {cat: idx for idx, cat in enumerate(CATEGORY_ORDER)}
    sorted_channels = sorted(
        channels,
        key=lambda c: (order_map.get(c.category, 99), c.name.casefold()),
    )

    for ch in sorted_channels:
        if ch.url in seen_urls:
            continue
        seen_urls.add(ch.url)
        lines.append(set_group_title(ch.extinf, ch.category))
        lines.extend(ch.vlc_opts)
        lines.append(ch.url)

    return "\n".join(lines) + "\n"


def main() -> int:
    print(f"Kaynak çekiliyor: {SOURCE_URL}")
    raw_m3u = fetch_source(SOURCE_URL)
    channels = parse_m3u(raw_m3u)
    print(f"Toplam bulunan kanal: {len(channels)}")

    for ch in channels:
        ch.category = assign_category(ch)

    working: list[Channel] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(check_stream, ch) for ch in channels]
        for future in concurrent.futures.as_completed(futures):
            ch, ok = future.result()
            if ok:
                working.append(ch)

    existing_urls = {ch.url for ch in working}
    existing_names = {ch.name.strip().casefold() for ch in working}
    for custom_ch in CUSTOM_CHANNELS:
        if (
            custom_ch.url not in existing_urls
            and custom_ch.name.strip().casefold() not in existing_names
        ):
            working.append(custom_ch)
            existing_urls.add(custom_ch.url)
            existing_names.add(custom_ch.name.strip().casefold())

    counts = {cat: 0 for cat in CATEGORY_ORDER}
    for ch in working:
        counts[ch.category] = counts.get(ch.category, 0) + 1

    output_content = build_m3u(working)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(output_content)

    print(f"Çalışan kanal sayısı: {len(working)} -> {OUTPUT_FILE}")
    for cat in CATEGORY_ORDER:
        print(f"  - {cat}: {counts[cat]}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
