import config
import re 
from urllib.parse import urljoin
from helpers import fetch, find_passwords, pull_links, in_scope, page_in_bounds, image_check
from collections import Counter

def dfs(start_url):
    stack = [start_url]
    visited = set()
    failed = []
    passwords = set()
    counts = Counter()

    while stack:
        url = stack.pop()
        if url in visited:
            continue
        visited.add(url)

        response, error = fetch(url)
        if response is None:
            failed.append((url, error))
            continue

        ctype = response.headers.get("Content-Type", "").split(";")[0]
        counts[ctype] += 1
        print(f"[200] {ctype:24} {url}")

        hits = set()

        # Headers, on every response: Set-Cookie, ETag, custom X- headers, etc.
        header_blob = "\r\n".join(f"{k}: {v}" for k, v in response.headers.items())
        hits |= find_passwords(header_blob)
        hits |= find_passwords(str(response.headers))          # catches Set-Cookie if present
        hits |= find_passwords("; ".join(f"{c.name}={c.value}" for c in response.cookies))

        if "html" in ctype or "text" in ctype:
            counts["html/text"] += 1
            hits |= find_passwords(response.text)
            for link in pull_links(response.text, url):
                if in_scope(link) and page_in_bounds(link) and link not in visited:
                    stack.append(link)
        elif ctype.startswith("image/"):
            counts["image"] += 1
            hits |= image_check(response.content)
        else:
            counts["other"] += 1
            hits |= find_passwords(response.content)
            if "javascript" in ctype or url.endswith(".js"):
                for path in re.findall(r'["\'](/[^"\']*?)["\']', response.text):
                    link = urljoin(url, path).split("#")[0]
                    if in_scope(link) and page_in_bounds(link) and link not in visited:
                        stack.append(link)

        if hits:
            new = hits - {config.DECOY}
            passwords |= new
            for h in new:
                print(f"        -> {h}")
 
    return visited, failed, passwords, counts



