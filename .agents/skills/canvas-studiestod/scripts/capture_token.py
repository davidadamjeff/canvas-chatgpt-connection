#!/usr/bin/env python3
"""Accept one Canvas token from a local browser form."""

import argparse
import json
import re
import secrets
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from time import monotonic
from urllib.parse import parse_qs

from sync_canvas import DEFAULT_CANVAS_ORIGIN, PROJECT_ROOT, canvas_origin, write_text_atomic


def capture_token() -> str:
    token = ""
    form_path = "/" + secrets.token_urlsafe(24)

    class TokenForm(BaseHTTPRequestHandler):
        timeout = 5

        def log_message(self, format: str, *args: object) -> None:
            pass

        def reply(self, status: int, body: str) -> None:
            content = ('<!doctype html><html lang="sv"><meta charset="utf-8">'
                       '<meta name="viewport" content="width=device-width, initial-scale=1">'
                       '<title>Anslut Canvas</title>' + body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(content)

        def allowed(self) -> bool:
            return self.path == form_path and self.headers.get("Host") == host

        def do_GET(self) -> None:
            if not self.allowed():
                self.reply(404, "<p>Formuläret hittades inte.</p>")
                return
            self.reply(
                200,
                '<main><h1>Anslut Canvas</h1>'
                '<p>Klistra in din godkända Canvas-token. Codex tar sedan hand om anslutningen.</p>'
                '<form method="post" autocomplete="off">'
                '<label for="token">Canvas-token</label> '
                '<input type="password" id="token" name="token" required maxlength="2000" '
                'autocomplete="off" spellcheck="false"> '
                '<button type="submit">Fortsätt</button></form></main>',
            )

        def do_POST(self) -> None:
            nonlocal token
            if not self.allowed() or self.headers.get("Origin") != f"http://{host}":
                self.reply(403, "<p>Använd formuläret på den lokala adressen.</p>")
                return
            size = self.headers.get("Content-Length", "")
            if not size.isdecimal() or not 1 <= int(size) <= 8192:
                self.reply(400, "<p>Inmatningen kunde inte läsas. Gå tillbaka och försök igen.</p>")
                return
            body = self.rfile.read(int(size)).decode("utf-8", errors="replace")
            values = parse_qs(body).get("token", [])
            value = values[0].strip() if len(values) == 1 else ""
            if not re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,2000}", value):
                self.reply(400, "<p>Kontrollera token och försök igen.</p>")
                return
            token = value
            self.reply(200, "<h1>Token mottagen</h1><p>Du kan stänga fliken. Codex kontrollerar nu åtkomsten.</p>")

    with HTTPServer(("127.0.0.1", 0), TokenForm) as server:
        host = f"127.0.0.1:{server.server_port}"
        print(json.dumps({"form_url": f"http://{host}{form_path}"}), flush=True)
        deadline = monotonic() + 300
        server.timeout = 1
        while not token and monotonic() < deadline:
            server.handle_request()
    if not token:
        raise RuntimeError("Formuläret stängdes efter fem minuter. Öppna ett nytt formulär för att försöka igen.")
    return token


def main() -> None:
    parser = argparse.ArgumentParser(description="Öppna ett lokalt inmatningsformulär för Canvas-token")
    parser.add_argument("--canvas-url", default=DEFAULT_CANVAS_ORIGIN)
    args = parser.parse_args()
    origin = canvas_origin(args.canvas_url)
    token = capture_token()

    PROJECT_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="canvas-setup-", dir=PROJECT_ROOT))
    path = folder / "keys.yaml"
    write_text_atomic(path, f"canvas:\n  base_url: {origin}\n  access_token: {token}\n")
    print(json.dumps({"keys_file": str(path)}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, KeyboardInterrupt) as error:
        raise SystemExit(str(error) or "Avbrutet.") from None
