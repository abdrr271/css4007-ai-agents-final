"""Open a local dashboard in the default browser, reusing an existing instance."""

from threading import Thread
from time import sleep
from urllib.request import build_opener, ProxyHandler
import webbrowser

from api_sentinel.__main__ import main

URL = "http://127.0.0.1:8765/"


def running():
    try:
        with build_opener(ProxyHandler({})).open(URL, timeout=1) as response:
            return b"<title>API Sentinel" in response.read(1024)
    except OSError:
        return False


def launch():
    for _ in range(60):
        if running():
            webbrowser.open(URL)
            return
        sleep(0.25)


if __name__ == "__main__":
    import sys
    if running():
        webbrowser.open(URL)
    else:
        print("Keep this window open while presenting. Press Ctrl+C to stop.")
        Thread(target=launch, daemon=True).start()
        sys.argv = ["api-sentinel", "web"]
        raise SystemExit(main())
