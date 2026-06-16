import httpx
from tools.registry import registry, Tool


async def web_fetch(url: str):
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            text = resp.text
            if len(text) > 3000:
                text = text[:3000] + "\n...(tron)>>"
            return text
    except Exception as e:
        return f"Loi lay URL: {e}"


registry.register(Tool(
    name="web_fetch",
    description="Doc noi dung tu URL",
    parameters={"url": "Duong dan URL can doc"},
    fn=web_fetch,
))
