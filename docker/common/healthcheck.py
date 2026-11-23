"""Generic container healthcheck probe for AuthLineage sandbox containers."""
import sys
import urllib.request

def main():
    port = sys.argv[1] if len(sys.argv) > 1 else "5000"
    path = sys.argv[2] if len(sys.argv) > 2 else "/health"
    url = f"http://127.0.0.1:{port}{path}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AuthLineage-HealthCheck"})
        with urllib.request.urlopen(req, timeout=3) as response:
            if response.status < 500:
                sys.exit(0)
            sys.exit(1)
    except Exception:
        sys.exit(1)

if __name__ == "__main__":
    main()

