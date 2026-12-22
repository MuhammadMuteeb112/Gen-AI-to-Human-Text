import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import errno
import os
import subprocess
import webbrowser
from urllib.request import urlopen
from pathlib import Path

from local_model import MODELS
from rewrite import TONES, rewrite

ENGINE_VERSION = "sentence-v1"
ASSETS = {
    "/": ("editor.html", "text/html"),
    "/editor.css": ("editor.css", "text/css"),
    "/editor.js": ("editor.js", "text/javascript"),
}


class Editor(BaseHTTPRequestHandler):
    def reply(self, status, data, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Inkwell-Engine", ENGINE_VERSION)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ASSETS:
            filename, mime = ASSETS[self.path]
            self.reply(200, Path(__file__).with_name(filename).read_bytes(), mime)
        elif self.path == "/models":
            self.reply(200, json.dumps(MODELS).encode())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/rewrite":
            return self.send_error(404)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 100000:
                return self.send_error(413)
            data = json.loads(self.rfile.read(size))
            draft, model = data["text"], data["model"]
            tone = data.get("tone", "natural")
            if tone not in TONES:
                raise ValueError()
            if not isinstance(draft, str) or not draft.strip() or len(draft) > 8000 or model not in MODELS:
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            return self.reply(400, b'{"error":"Choose a model and enter 1 to 8000 characters."}')
        try:
            result = rewrite(draft, model, tone)
        except (OSError, ValueError, KeyError):
            return self.reply(503, b'{"error":"Local model unavailable. Check that Ollama is running and retry."}')
        self.reply(200, json.dumps(result).encode())


class EditorServer(ThreadingHTTPServer):
    # Avoid two Windows processes serving different code on the same port.
    allow_reuse_address = os.name != "nt"


def open_editor(url):
    for browser in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
        for location in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            root = os.environ.get(location)
            if root and (Path(root) / browser).is_file():
                try:
                    subprocess.Popen([str(Path(root) / browser), url])
                    return
                except OSError:
                    continue
    webbrowser.open_new_tab(url)


def main():
    # A running older editor can serve fresh JS from disk but still use stale Python.
    for port in (8765, 8766):
        url = f"http://127.0.0.1:{port}/"
        try:
            server = EditorServer(("127.0.0.1", port), Editor)
            break
        except OSError as error:
            if error.errno not in (errno.EADDRINUSE, 10048):
                raise
            try:
                with urlopen(url + "models", timeout=2) as response:
                    if response.headers.get("X-Inkwell-Engine") == ENGINE_VERSION and json.load(response) == list(MODELS):
                        open_editor(url)
                        return
            except (OSError, ValueError):
                continue
    else:
        raise RuntimeError("Ports 8765 and 8766 are busy. Close the older editor and try again.")
    with server:
        print(f"Draft editor: {url}  (Ctrl+C to stop)", flush=True)
        open_editor(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
