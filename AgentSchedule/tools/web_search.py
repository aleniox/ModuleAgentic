from ddgs import DDGS
from tools.registry import registry, Tool


async def web_search(query: str):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        if not results:
            return "Khong tim thay ket qua."
        lines = []
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. {r['title']}\n   {r['href']}\n   {r['body']}")
        return "\n\n".join(lines)
    except Exception as e:
        return f"Loi tim kiem: {e}"


registry.register(Tool(
    name="web_search",
    description="Tim kiem thong tin tren web",
    parameters={"query": "Cau truy van tim kiem"},
    fn=web_search,
))
