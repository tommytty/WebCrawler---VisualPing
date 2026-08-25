from dfs import dfs
import config

if __name__ == "__main__":
    visited, failed, passwords, counts = dfs(config.START_URL)
    print(f"\nVisited: {len(visited)} pages")
    print(f"Failed: {len(failed)}")
    print(f"Passwords found: {len(passwords)}")
    for p in sorted(passwords):
        print(f"  {p}")
    if failed:
        print("\nFailures:")
        for url, reason in failed:
            print(f"  {reason}  {url}")

    print("\nBy route:")
    for k in ("html/text", "image", "other"):
        print(f"  {k:10} {counts[k]}")

    print("\nBy content-type:")
    for ctype, n in sorted(counts.items()):
        if "/" in ctype:          # skip the route keys, show only real MIME types
            print(f"  {ctype:28} {n}")