import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import errno
import os
import subprocess
import webbrowser
from urllib.request import urlopen
from pathlib import Path

from local_model import MODELS
from rewrite import rewrite


class Editor(BaseHTTPRequestHandler):
    def reply(self, status, data, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.reply(200, Path(__file__).with_name("editor.html").read_bytes(), "text/html")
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
            if not isinstance(draft, str) or not draft.strip() or len(draft) > 8000 or model not in MODELS:
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            return self.reply(400, b'{"error":"Choose a model and enter 1 to 8000 characters."}')
        try:
            result = rewrite(draft, model)
        except (OSError, ValueError, KeyError):
            return self.reply(503, b'{"error":"Local model unavailable. Check that Ollama is running and retry."}')
        self.reply(200, json.dumps(result).encode())


URL = "http://127.0.0.1:8765/"


def open_editor():
    for browser in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
        for location in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            root = os.environ.get(location)
            if root and (Path(root) / browser).is_file():
                try:
                    subprocess.Popen([str(Path(root) / browser), URL])
                    return
                except OSError:
                    continue
    webbrowser.open_new_tab(URL)


def main():
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8765), Editor)
    except OSError as error:
        if error.errno not in (errno.EADDRINUSE, 10048):
            raise
        with urlopen(URL + "models", timeout=2) as response:
            if json.load(response) != list(MODELS):
                raise RuntimeError("Another application is using port 8765.") from error
        open_editor()
        return
    with server:
        print(f"Draft editor: {URL}  (Ctrl+C to stop)", flush=True)
        open_editor()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
