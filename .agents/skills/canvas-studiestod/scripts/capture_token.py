#!/usr/bin/env python3
"""Accept one Canvas token from a local browser form."""

import argparse
import base64
import hashlib
import html
import json
import re
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from time import monotonic
from urllib.parse import parse_qs

from sync_canvas import (
    DEFAULT_CANVAS_ORIGIN,
    PROJECT_ROOT,
    canvas_origin,
    exclusive_sync_lock,
    write_text_atomic,
)


FORM_FILE = Path(__file__).resolve().parents[1] / "assets" / "token-form.html"
BACKUP_FILE = PROJECT_ROOT / ".study-tools" / "token-backup.yaml"


def capture_token(origin: str) -> Path:
    saved = False
    form_path = "/" + secrets.token_urlsafe(24)
    template = FORM_FILE.read_text(encoding="utf-8")
    styles = template.split("<style>", 1)[1].split("</style>", 1)[0]
    script = template.split("<script>", 1)[1].split("</script>", 1)[0]
    style_hash = base64.b64encode(hashlib.sha256(styles.encode()).digest()).decode()
    script_hash = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    before_content = template.split("<!-- canvas-content-start -->", 1)[0]
    after_content = template.split("<!-- canvas-content-end -->", 1)[1]

    class TokenForm(BaseHTTPRequestHandler):
        timeout = 5

        def log_message(self, format: str, *args: object) -> None:
            pass

        def reply(self, status: int, page: str) -> None:
            content = page.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Security-Policy",
                f"default-src 'none'; style-src 'sha256-{style_hash}'; "
                f"script-src 'sha256-{script_hash}'; connect-src 'self'; "
                "form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.end_headers()
            self.wfile.write(content)

        def allowed(self) -> bool:
            return self.path == form_path and self.headers.get("Host") == host

        def message(self, status: int, heading: str, message: str) -> None:
            page = (
                f"{before_content}<h1>{html.escape(heading)}</h1>"
                f'<p class="intro">{html.escape(message)}</p>{after_content}'
            )
            self.reply(status, page)

        def field_error(self, message: str) -> None:
            page = template.replace(
                "<!-- canvas-feedback -->",
                f'<p class="feedback" role="alert">{html.escape(message)}</p>',
            )
            self.reply(400, page)

        def do_GET(self) -> None:
            if not self.allowed():
                self.message(404, "Formuläret hittades inte", "Öppna länken från Codex igen.")
                return
            self.reply(200, template)

        def do_POST(self) -> None:
            nonlocal saved
            if not self.allowed() or self.headers.get("Origin") != f"http://{host}":
                self.message(403, "Formuläret kunde inte skickas", "Öppna den lokala länken från Codex igen.")
                return
            size = self.headers.get("Content-Length", "")
            if not size.isdecimal() or not 1 <= int(size) <= 8192:
                self.field_error("Inmatningen kunde inte läsas. Klistra in token igen.")
                return
            body = self.rfile.read(int(size)).decode("utf-8", errors="replace")
            values = parse_qs(body).get("token", [])
            value = values[0].strip() if len(values) == 1 else ""
            if not re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,2000}", value):
                self.field_error("Kontrollera att hela token är kopierad och försök igen.")
                return
            try:
                with exclusive_sync_lock():
                    write_text_atomic(BACKUP_FILE, f"canvas:\n  base_url: {origin}\n  access_token: {value}\n")
            except (OSError, RuntimeError):
                self.message(500, "Token kunde inte sparas", "Kontrollera åtkomsten till studiemappen och försök igen.")
                return
            saved = True
            self.message(200, "Token mottagen", "Du kan stänga fliken. Codex kontrollerar åtkomsten.")

    with HTTPServer(("127.0.0.1", 0), TokenForm) as server:
        host = f"127.0.0.1:{server.server_port}"
        print(json.dumps({"form_url": f"http://{host}{form_path}"}), flush=True)
        deadline = monotonic() + 300
        server.timeout = 1
        while not saved and monotonic() < deadline:
            server.handle_request()
    if not saved:
        raise RuntimeError("Formuläret stängdes efter fem minuter. Öppna ett nytt formulär för att försöka igen.")
    return BACKUP_FILE


def main() -> None:
    parser = argparse.ArgumentParser(description="Öppna ett lokalt inmatningsformulär för Canvas-token")
    parser.add_argument("--canvas-url", default=DEFAULT_CANVAS_ORIGIN)
    args = parser.parse_args()
    origin = canvas_origin(args.canvas_url)
    path = capture_token(origin)
    print(json.dumps({"keys_file": str(path)}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, KeyboardInterrupt) as error:
        raise SystemExit(str(error) or "Avbrutet.") from None
