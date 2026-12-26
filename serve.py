from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
FILES = {f"/audio/{i}.mp3": ROOT / "audio" / f"{i}.mp3" for i in range(1, 13)}
FILES.update({f"/audio/guide{i}.mp3": ROOT / "audio" / f"guide{i}.mp3" for i in range(1, 13)})
for name, path in list(FILES.items()):
    for pace in ("75", "125", "150", "200"):
        FILES[f"/audio/{pace}/{path.name}"] = path.parent / pace / path.name
FILES["/"] = FILES["/index.html"] = ROOT / "index.html"


class Guide(BaseHTTPRequestHandler):
    def do_GET(self):
        path = FILES.get(urlsplit(self.path).path)
        if not path or not path.is_file():
            self.send_error(404)
            return
        audio = path.suffix == ".mp3"
        size = path.stat().st_size
        start, end = 0, size - 1
        requested = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        partial = bool(audio and requested and any(requested.groups()))
        if partial:
            left, right = requested.groups()
            if left:
                start = int(left)
                if right:
                    end = min(end, int(right))
            else:
                start = max(0, size - int(right))
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
        self.send_response(206 if partial else 200)
        if partial:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if audio:
            self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", "audio/mpeg" if audio else "text/html; charset=utf-8")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Security-Policy", "default-src 'none'; media-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        if self.command == "GET":
            with path.open("rb") as source:
                source.seek(start)
                self.wfile.write(source.read(end - start + 1))

    do_HEAD = do_GET


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8766), Guide).serve_forever()
