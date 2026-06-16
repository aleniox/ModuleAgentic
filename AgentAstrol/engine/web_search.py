"""Web Search Module - Tra cứu thông tin Tử Vi từ internet"""
import json
import hashlib
import os
import time
from typing import Optional
from urllib.parse import quote_plus


class WebSearchEngine:
    """Engine tìm kiếm và trích xuất thông tin Tử Vi từ internet.

    Hỗ trợ:
    - Tìm kiếm từ khóa liên quan đến Tử Vi
    - Trích xuất nội dung từ các website tử vi phổ biến
    - Cache kết quả
    """

    CACHE_DIR = None  # lazy init

    SOURCES = [
        "tuvivietnam.com",
        "tuvilyso.com",
        "tuvihoccung.com",
        "tuviblackburn.com",
        "tuviblog.com",
        "tuvitructuyen.com",
    ]

    def __init__(self, cache_dir: Optional[str] = None):
        if cache_dir:
            self.CACHE_DIR = cache_dir
        else:
            self.CACHE_DIR = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                ".cache", "web_search"
            )
        os.makedirs(self.CACHE_DIR, exist_ok=True)

    def _cache_key(self, url: str) -> str:
        return hashlib.md5(url.encode()).hexdigest()

    def _cache_get(self, key: str) -> Optional[str]:
        path = os.path.join(self.CACHE_DIR, key)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return f.read()
        return None

    def _cache_set(self, key: str, content: str):
        path = os.path.join(self.CACHE_DIR, key)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def search(self, query: str, top_n: int = 5) -> list[dict]:
        """Tìm kiếm thông tin Tử Vi trên internet.

        Sử dụng Bing search API hoặc fallback google search.
        Trả về danh sách {title, url, snippet}.

        Args:
            query: Từ khóa tìm kiếm.
            top_n: Số kết quả tối đa.

        Returns:
            Danh sách kết quả tìm kiếm.
        """
        results = []
        cache_key = f"search_{hashlib.md5(query.encode()).hexdigest()}.json"
        cached = self._cache_get(cache_key)
        if cached:
            return json.loads(cached)

        try:
            results = self._fetch_search_results(query, top_n)
        except Exception as e:
            results = [{"title": "Lỗi tìm kiếm", "url": "", "snippet": f"Không thể tra cứu: {e}"}]

        self._cache_set(cache_key, json.dumps(results, ensure_ascii=False))
        return results

    def _fetch_search_results(self, query: str, top_n: int) -> list[dict]:
        """Fetch search results using available search API."""
        try:
            import requests
        except ImportError:
            return [{"title": "requests không được cài", "url": "", "snippet": "Cài: pip install requests"}]

        encoded = quote_plus(query)

        # Try DuckDuckGo (free, no API key needed)
        ddg_url = f"https://lite.duckduckgo.com/lite/?q={encoded}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }

        try:
            resp = requests.get(ddg_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                return self._parse_ddg_results(resp.text, top_n)
        except Exception:
            pass

        # Fallback: try Bing
        bing_url = f"https://www.bing.com/search?q={encoded}"
        try:
            resp = requests.get(bing_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                return self._parse_bing_results(resp.text, top_n)
        except Exception:
            pass

        return [{"title": "Không tìm thấy kết quả", "url": "", "snippet": f"Không có kết quả cho: {query}"}]

    def _parse_ddg_results(self, html: str, top_n: int) -> list[dict]:
        """Parse DuckDuckGo lite search results."""
        import re
        results = []
        # Simple regex extraction
        links = re.findall(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', html)
        snippets = re.findall(r'<td class="result-snippet">(.*?)</td>', html, re.DOTALL)

        for i, (url, title) in enumerate(links):
            if i >= top_n:
                break
            snippet = snippets[i].strip() if i < len(snippets) else ""
            # Clean HTML tags from snippet
            snippet = re.sub(r'<[^>]+>', '', snippet)
            results.append({
                "title": re.sub(r'<[^>]+>', '', title).strip(),
                "url": url,
                "snippet": snippet[:300],
            })

        return results

    def _parse_bing_results(self, html: str, top_n: int) -> list[dict]:
        """Parse Bing search results."""
        import re
        results = []
        # Extract result blocks
        blocks = re.findall(r'<li class="b_algo">(.*?)</li>', html, re.DOTALL)
        for block in blocks[:top_n]:
            title_match = re.search(r'<h2><a[^>]*>(.*?)</a></h2>', block)
            url_match = re.search(r'<a[^>]*href="(https?://[^"]+)"', block)
            snippet_match = re.search(r'<div class="b_caption"[^>]*>.*?<p>(.*?)</p>', block, re.DOTALL)

            title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip() if title_match else ""
            url = url_match.group(1) if url_match else ""
            snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip() if snippet_match else ""
            snippet = snippet[:300]

            results.append({"title": title, "url": url, "snippet": snippet})

        return results

    def fetch_page_content(self, url: str, max_length: int = 5000) -> str:
        """Tải nội dung trang web và trích xuất văn bản.

        Args:
            url: URL cần tải.
            max_length: Độ dài tối đa văn bản trả về.

        Returns:
            Nội dung văn bản của trang.
        """
        cache_key = self._cache_key(url)
        cached = self._cache_get(cache_key)
        if cached:
            return cached[:max_length]

        try:
            import requests
            from html.parser import HTMLParser
        except ImportError:
            return "requests không được cài đặt. Cài: pip install requests"

        class TextExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.text_parts = []
                self.skip = False

            def handle_data(self, data):
                data = data.strip()
                if data:
                    self.text_parts.append(data)

            def handle_endtag(self, tag):
                if tag in ('p', 'br', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li'):
                    self.text_parts.append('\n')

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        try:
            resp = requests.get(url, headers=headers, timeout=20)
            resp.encoding = 'utf-8'
            extractor = TextExtractor()
            extractor.feed(resp.text)
            text = ' '.join(extractor.text_parts)
            # Clean extra whitespace
            import re
            text = re.sub(r'\n{3,}', '\n\n', text)
            text = text.strip()
            self._cache_set(cache_key, text[:50000])
            return text[:max_length]
        except Exception as e:
            return f"Lỗi khi tải trang: {e}"

    def search_tuvi_knowledge(self, query: str) -> str:
        """Tra cứu kiến thức Tử Vi tổng hợp từ nhiều nguồn.

        Kết hợp tìm kiếm web + các nguồn có sẵn.

        Args:
            query: Câu hỏi hoặc từ khóa về Tử Vi.

        Returns:
            Kết quả tổng hợp từ các nguồn.
        """
        search_results = self.search(query, top_n=3)
        parts = [f"📖 **Tra cứu: {query}**", ""]

        for i, result in enumerate(search_results, 1):
            title = result.get("title", "")
            url = result.get("url", "")
            snippet = result.get("snippet", "")
            parts.append(f"**Nguồn {i}**: {title}")
            if url:
                parts.append(f"  URL: {url}")
            if snippet:
                parts.append(f"  Nội dung: {snippet}")
            parts.append("")

        if len(search_results) == 1 and "lỗi" in search_results[0].get("snippet", "").lower():
            return search_results[0]["snippet"]

        return "\n".join(parts).strip()

    def fetch_tuvi_source(self, source_name: str, star_name: str) -> str:
        """Tìm kiếm thông tin về một sao từ các nguồn Tử Vi uy tín.

        Args:
            source_name: Tên nguồn (tuvivietnam, tuvilyso, ...).
            star_name: Tên sao cần tra cứu.

        Returns:
            Nội dung tra cứu được.
        """
        query = f"{star_name} ý nghĩa sao tử vi"
        result = self.search_tuvi_knowledge(query)

        # Try to fetch more detailed content from the top result
        search_results = self.search(query, top_n=1)
        if search_results and search_results[0].get("url"):
            detail = self.fetch_page_content(search_results[0]["url"])
            if detail and len(detail) > 100:
                result += f"\n\n**Chi tiết thêm:**\n{detail[:2000]}"

        return result
