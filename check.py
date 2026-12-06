import json
import os
import sys
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = "https://egy.voxcinemas.com/movies/whatson"
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
FILE = "seen.json"


def fetch_html(url: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--disable-http2",
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            ignore_https_errors=True,
        )
        page = context.new_page()
        page.set_default_timeout(45000)
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        html = page.content()
        browser.close()
        return html


try:
    html = fetch_html(URL)
except Exception as e:
    print("فشل فتح الصفحة بـ Playwright:", e)
    sys.exit(1)

soup = BeautifulSoup(html, "html.parser")
movies = {}

for a in soup.select('a[href*="/movies/"]'):
    href = a.get("href", "").strip()
    path = urlparse(href).path.rstrip("/")

    if not path or path in ("/movies", "/movies/whatson", "/ar/movies", "/ar/movies/whatson"):
        continue

    if "/movies/" not in path:
        continue

    title = (
        a.get("title")
        or a.get("aria-label")
        or a.get_text(" ", strip=True)
    ).strip()

    if title and title.lower() not in ("book", "view movie", "احجز"):
        full_url = urljoin(URL, path)
        movies[full_url] = " ".join(title.split())

print("لقيت", len(movies), "فيلم")

if not movies:
    print("مفيش أفلام اتقرأت")
    sys.exit(1)

seen = set(json.load(open(FILE, encoding="utf-8"))) if os.path.exists(FILE) else None

if seen is not None:
    new_movies = [link for link in movies.keys() if link not in seen]
    for link in new_movies:
        requests.get(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            params={
                "chat_id": CHAT_ID,
                "text": f"فيلم جديد نزل في فوكس:\n{movies[link]}\n{link}",
            },
            timeout=20,
        )

merged = sorted((seen or set()) | set(movies.keys()))
with open(FILE, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)
