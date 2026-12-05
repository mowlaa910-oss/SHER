import os
from urllib.parse import quote, urljoin
import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

port = int(os.environ.get("PORT", 8000))
mcp = FastMCP("HozepoemLibrary", host="0.0.0.0", port=port)

BASE_URL = "https://hozepoem.ir"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
}


@mcp.tool()
async def search_hozepoem(query: str) -> str:
    """جستجوی شعر، موضوع یا نام شاعر در سایت شعر حوزه (hozepoem.ir)"""
    search_url = f"{BASE_URL}/Search-Results?search={quote(query)}"
    async with httpx.AsyncClient(headers=HEADERS, timeout=20.0, follow_redirects=True) as client:
        response = await client.get(search_url)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    results = []
    seen_links = set()

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        title = a.get_text(" ", strip=True)
        if not title or len(title) < 4:
            continue
        full_url = urljoin(BASE_URL, href)
        if not full_url.startswith(BASE_URL) or full_url in seen_links:
            continue
        if any(skip in href.lower() for skip in ["login", "register", "search-results", "javascript", "#"]):
            continue

        seen_links.add(full_url)
        parent_text = a.parent.get_text(" ", strip=True) if a.parent else ""
        snippet = parent_text[:220] if len(parent_text) > len(title) else ""
        results.append(f"- عنوان: {title}\n  لینک: {full_url}\n  خلاصه: {snippet}")

    if not results:
        raw_text = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())
        return f"لینک ساختاریافته یافت نشد. متن صفحه نتایج:\n\n{raw_text[:4000]}"

    return "\n\n".join(results[:20])


@mcp.tool()
async def get_poem_text(url: str) -> str:
    """دریافت متن کامل شعر و مشخصات شاعر از لینک یک صفحه در سایت hozepoem.ir"""
    if not url.startswith(BASE_URL):
        return "لینک باید مربوط به دامنه hozepoem.ir باشد."

    async with httpx.AsyncClient(headers=HEADERS, timeout=20.0, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    lines = [line.strip() for line in soup.get_text("\n").splitlines() if line.strip()]
    return "\n".join(lines)[:6000]


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
