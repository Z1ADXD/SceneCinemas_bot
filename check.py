import json
import os
import sys
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

URL = "https://egy.voxcinemas.com/movies/whatson"
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
FILE = "seen.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
}

resp = requests.get(URL, timeout=25, headers=HEADERS)
print("Status code:", resp.status_code)

if resp.status_code != 200:
    print("فشل تحميل الصفحة أو تم حظر الطلب من الموقع")
    sys.exit(1)

soup = BeautifulSoup(resp.text, "html.parser")
movies = {}

for a in soup.select('a[href*="/movies/"]'):
    href = a.get("href", "").strip()
    path = urlparse(href).path.rstrip("/")

    # استبعاد صفحة whatson نفسها وأي روابط غير صفحة فيلم مفرد
    if not path or path in ("/movies", "/movies/whatson", "/ar/movies", "/ar/movies/whatson"):
        continue

    if "/movies/" not in path:
        continue

    title = (
        a.get("title")
        or a.get("aria-label")
        or a.get_text(" ", strip=True)
    ).strip()

    # تجاهل النصوص الفاضية أو أزرار الحجز فقط لو مفيش اسم واضح
    if title and title.lower() not in ("book", "view movie", "احجز"):
        full_url = urljoin(URL, path)
        movies[full_url] = " ".join(title.split())

print("لقيت", len(movies), "فيلم")

if not movies:
    print("مفيش أفلام اتقرأت — احتمال الصفحة بتحمل بجافا سكريبت أو محمية")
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
