
name: Update Turkey M3U Playlist

on:
  schedule:
    # Her gün Türkiye saatiyle 07:00 (04:00 UTC) çalışır
    - cron: "0 4 * * *"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update-m3u:
    runs-on: ubuntu-latest

    steps:
      - name: Depoyu indir
        uses: actions/checkout@v4

      - name: Python kur
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Kanalları çek, doğrula ve kategorize et
        run: python update_playlist.py

      - name: Değişiklik varsa commit ve push yap
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add kanallar.m3u
          if git diff --staged --quiet; then
            echo "Listede değişiklik yok."
          else
            git commit -m "Otomatik güncelleme: kanallar.m3u ($(date -u +'%Y-%m-%d'))"
            git push
          fi
