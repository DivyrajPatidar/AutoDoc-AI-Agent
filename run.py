"""
run.py — Launch the Document Agent and automatically open the browser.

Usage:
    python run.py

This is equivalent to running `uvicorn main:app --reload` but it also
opens http://127.0.0.1:<port> in your default browser automatically,
so you don't have to copy/paste the URL from the terminal.

If port 8000 is already in use, it automatically finds the next free port.
"""

import socket
import threading
import time
import webbrowser

import uvicorn

HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def _find_free_port(start: int = DEFAULT_PORT) -> int:
    """Return the first free TCP port starting from `start`."""
    port = start
    while True:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((HOST, port))
                return port
            except OSError:
                port += 1


def _open_browser(url: str) -> None:
    """Wait briefly for the server to be ready, then open the browser."""
    time.sleep(1.5)
    webbrowser.open(url)


if __name__ == "__main__":
    port = _find_free_port()
    url  = f"http://{HOST}:{port}"

    # Launch the browser in the background after the server is up.
    threading.Thread(target=_open_browser, args=(url,), daemon=True).start()

    print(f"\n🚀  Starting Document Agent — browser will open at {url}\n")

    uvicorn.run(
        "main:app",
        host=HOST,
        port=port,
        reload=True,
    )
