import requests
from bs4 import BeautifulSoup


def fetch_url_text(url: str, max_chars: int = 8000) -> str:
    """Scrape a URL and return cleaned text (scripts/styles stripped)."""
    r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    return text[:max_chars]
