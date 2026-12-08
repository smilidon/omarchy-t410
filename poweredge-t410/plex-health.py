"""Read-only Plex identity probe, run inside Home Assistant."""
import json
from pathlib import Path
import urllib.request
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def check():
    try:
        url = Path(__file__).with_name("plex-local-url.txt").read_text().strip()
        parsed = urllib.parse.urlsplit(url)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.path != "/identity"):
            return "unavailable"
        _ = parsed.port
    except (OSError, ValueError):
        return "unavailable"
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(url, timeout=5) as response:
            if response.status != 200:
                return "offline"
            body = response.read(65537)
        if len(body) > 65536:
            return "offline"
        root = ET.fromstring(body)
        return "online" if root.tag == "MediaContainer" and root.get("machineIdentifier") else "offline"
    except (urllib.error.HTTPError, ET.ParseError):
        return "offline"
    except (OSError, ValueError):
        return "offline"

if __name__ == "__main__":
    print(json.dumps({"status": check()}))
