#!/usr/bin/env python3
"""Read-only Canvas sync for students."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from time import monotonic, sleep
from typing import Any, Callable
from urllib.parse import quote, urlencode, urljoin, urlparse


PROJECT_ROOT = Path.home() / "Canvas-studiestod"
CONFIG_FILE = PROJECT_ROOT / "installation.json"
SUMMARY_FILE = PROJECT_ROOT / "CANVAS-AKTUELLT.md"
LAST_RUN_FILE = PROJECT_ROOT / ".study-tools" / "canvas-last-run.json"
LOCK_FILE = PROJECT_ROOT / ".study-tools" / "canvas-sync.lock"
GLOBAL_OUTPUT_DIR = PROJECT_ROOT / "CANVAS"
DEFAULT_CANVAS_ORIGIN = "https://hv.instructure.com"
GLOBAL_CONTEXT = {"id": "self", "code": "GLOBAL", "name": "Canvas-konto"}
CANVAS_REQUEST_ATTEMPTS = 3
CANVAS_REQUEST_TIMEOUT_SECONDS = 45
CANVAS_PROCESS_TIMEOUT_SECONDS = 50
CANVAS_RETRY_DELAYS_SECONDS = (1, 3)
RETRYABLE_CURL_CODES = {5, 6, 7, 18, 28, 52, 55, 56}
RETRYABLE_HTTP_STATUSES = {408, 425, 429, 500, 502, 503, 504}


class TextExtractor(HTMLParser):
    BLOCK_TAGS = {
        "address", "article", "aside", "blockquote", "br", "div", "figcaption",
        "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header",
        "hr", "li", "main", "nav", "ol", "p", "pre", "section", "table",
        "tbody", "td", "th", "thead", "tr", "ul",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")
        if tag.lower() == "li":
            self.parts.append("- ")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        raw = html.unescape("".join(self.parts)).replace("\xa0", " ")
        raw = re.sub(r"[ \t]+", " ", raw)
        raw = re.sub(r" *\n *", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip()


def html_to_text(value: str | None) -> str:
    parser = TextExtractor()
    parser.feed(value or "")
    parser.close()
    return parser.text()


def canvas_origin(value: str) -> str:
    parsed = urlparse(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.path not in ("", "/")
        or parsed.params or parsed.query or parsed.fragment
    ):
        raise RuntimeError(f"Ange Canvas startsida, till exempel {DEFAULT_CANVAS_ORIGIN}")
    return f"https://{parsed.netloc}"


def load_configuration() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        raise RuntimeError("Ingen installation hittades. Kör setup först.")
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise RuntimeError("Den lokala installationsfilen kunde inte läsas.") from None


def client_from_config(config: dict[str, Any]) -> CanvasClient:
    return CanvasClient(canvas_origin(config["base_url"]), config["access_token"])


def validate_course_registry(courses: list[dict[str, str]]) -> None:
    required = {"id", "code", "name", "announcements_url", "output_dir"}
    seen_ids: set[str] = set()
    seen_codes: set[str] = set()
    seen_outputs: set[Path] = set()
    project_root = PROJECT_ROOT.resolve()
    for course in courses:
        missing = required.difference(course)
        if missing:
            raise RuntimeError(
                f"Kursvalet saknar {', '.join(sorted(missing))} för en kurs"
            )
        course_id = str(course["id"])
        course_code = str(course["code"]).casefold()
        output = (PROJECT_ROOT / course["output_dir"]).resolve()
        try:
            output.relative_to(project_root)
        except ValueError as error:
            raise RuntimeError(
                f"Ogiltig lagringsplats utanför projektet för {course['code']}"
            ) from error
        if course_id in seen_ids or course_code in seen_codes or output in seen_outputs:
            raise RuntimeError(
                f"Kursvalet innehåller en dubblett för {course['code']}"
            )
        seen_ids.add(course_id)
        seen_codes.add(course_code)
        seen_outputs.add(output)


@contextmanager
def exclusive_sync_lock() -> Any:
    PROJECT_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOCK_FILE.open("a+b") as lock_handle:
        try:
            if os.name == "nt":
                import msvcrt

                lock_handle.seek(0)
                msvcrt.locking(lock_handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("Canvas ChatGPT Connection körs redan. Försök igen när körningen är klar.") from None
        try:
            yield
        finally:
            if os.name == "nt":
                lock_handle.seek(0)
                msvcrt.locking(lock_handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)


def curl_config_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


class CanvasClient:
    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        if not re.fullmatch(r"[!-~]+", token):
            raise RuntimeError("Canvas-token är tom eller innehåller ogiltiga tecken.")
        self.token = token
        parsed = urlparse(self.base_url)
        self.expected_host = parsed.netloc
        self.curl = shutil.which("curl.exe" if os.name == "nt" else "curl")
        if not self.curl:
            raise RuntimeError("curl saknas. Installera curl och försök igen.")

    def get_page(self, url: str) -> tuple[Any, str | None]:
        parsed = urlparse(url)
        if (
            parsed.scheme != "https"
            or parsed.netloc != self.expected_host
            or not parsed.path.startswith("/api/v1/")
        ):
            raise RuntimeError("Avbröt ett anrop utanför Canvas API på den valda domänen.")
        config = "\n".join(
            [
                "silent",
                "show-error",
                "fail",
                "connect-timeout = 10",
                f"max-time = {CANVAS_REQUEST_TIMEOUT_SECONDS}",
                'user-agent = "Canvas-ChatGPT-Connection/1.0"',
                'header = "Accept: application/json"',
                f'header = "Authorization: Bearer {curl_config_escape(self.token)}"',
                "",
            ]
        )
        with tempfile.TemporaryDirectory(prefix="canvas-chatgpt-connection-") as temporary_dir:
            temporary = Path(temporary_dir)
            headers_path = temporary / "headers"
            body_path = temporary / "body"
            result = None
            response_headers = ""
            request_started = monotonic()
            for attempt in range(1, CANVAS_REQUEST_ATTEMPTS + 1):
                try:
                    result = subprocess.run(
                        [
                            self.curl,
                            "--disable",
                            "--globoff",
                            "--proto", "=https",
                            "--request", "GET",
                            "--config", "-",
                            "--dump-header", str(headers_path),
                            "--output", str(body_path),
                            "--url", url,
                        ],
                        input=config,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        capture_output=True,
                        timeout=CANVAS_PROCESS_TIMEOUT_SECONDS,
                    )
                except subprocess.TimeoutExpired:
                    detail = (
                        f"processöverskridande tidsgräns "
                        f"({CANVAS_PROCESS_TIMEOUT_SECONDS} s)"
                    )
                    curl_code = None
                else:
                    response_headers = (
                        headers_path.read_text(encoding="utf-8", errors="replace")
                        if headers_path.exists()
                        else ""
                    )
                    if result.returncode == 0:
                        break
                    detail = result.stderr.strip() or "okänt curl-fel"
                    detail = detail.replace(url, "[Canvas-anrop]")
                    detail = detail.replace(self.base_url, "[Canvas]")
                    detail = detail.replace(self.token, "[hemlig token]")
                    curl_code = result.returncode

                status_codes = re.findall(r"^HTTP/\S+\s+(\d{3})", response_headers, re.MULTILINE)
                http_status = int(status_codes[-1]) if status_codes else None
                retryable = (
                    curl_code in RETRYABLE_CURL_CODES
                    or http_status in RETRYABLE_HTTP_STATUSES
                )
                if retryable and attempt < CANVAS_REQUEST_ATTEMPTS:
                    sleep(CANVAS_RETRY_DELAYS_SECONDS[attempt - 1])
                    continue

                status_text = f"curl {curl_code}" if curl_code is not None else "timeout"
                if http_status is not None:
                    status_text += f", HTTP {http_status}"
                elapsed = monotonic() - request_started
                raise RuntimeError(
                    f"Canvas GET {parsed.path} misslyckades efter {attempt} "
                    f"försök ({status_text}, {elapsed:.1f} s): {detail}"
                ) from None

            assert result is not None
            try:
                payload = json.loads(body_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as error:
                raise RuntimeError("Canvas returnerade inte giltig JSON") from error
            next_url = self._next_link(headers_path.read_text(encoding="utf-8"))
            return payload, next_url

    @staticmethod
    def _next_link(headers: str) -> str | None:
        for line in headers.splitlines():
            if line.lower().startswith("link:"):
                for target, relation in re.findall(r'<([^>]+)>;\s*rel="([^"]+)"', line):
                    if relation == "next":
                        return target
        return None

    def get_all(self, path: str, params: list[tuple[str, str]]) -> list[dict[str, Any]]:
        url = f"{self.base_url}{path}?{urlencode(params)}"
        items: list[dict[str, Any]] = []
        while url:
            page, url = self.get_page(url)
            if not isinstance(page, list):
                raise RuntimeError(f"Canvas returnerade oväntat format för {path}")
            items.extend(item for item in page if isinstance(item, dict))
        return items

    def get_object(
        self, path: str, params: list[tuple[str, str]] | None = None
    ) -> dict[str, Any]:
        query = f"?{urlencode(params)}" if params else ""
        payload, _ = self.get_page(f"{self.base_url}{path}{query}")
        if not isinstance(payload, dict):
            raise RuntimeError(f"Canvas returnerade oväntat format för {path}")
        return payload


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def stable_hash(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def announcement_content_hash(record: dict[str, Any]) -> str:
    ignored = {
        "content_hash",
        "first_seen_at",
        "last_seen_at",
        "last_changed_at",
        "is_current",
        "missing_since_at",
        "read_state",
        "unread_count",
    }
    return stable_hash({key: value for key, value in record.items() if key not in ignored})


def collection_content_hash(source_name: str, data: dict[str, Any]) -> str:
    def clean(value: Any) -> Any:
        if isinstance(value, dict):
            result = {}
            for key, child in value.items():
                if key == "canvadoc_session_url" or key == "_detail_error":
                    continue
                if source_name == "Canvas Enrollments" and key in {
                    "last_activity_at",
                    "total_activity_time",
                }:
                    continue
                result[key] = clean(child)
            return result
        if isinstance(value, list):
            return [clean(child) for child in value]
        return value

    return stable_hash(clean(data))


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def write_json_atomic(path: Path, value: Any) -> None:
    write_text_atomic(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    )
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            temporary.write(content)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def attachment_record(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {}
    return {
        key: item.get(key)
        for key in ("id", "display_name", "filename", "content-type", "url", "size")
        if item.get(key) is not None
    }


def normalize_announcement(item: dict[str, Any], course: dict[str, str]) -> dict[str, Any]:
    author = item.get("author") if isinstance(item.get("author"), dict) else {}
    message_html = item.get("message") or ""
    record = {
        "id": str(item.get("id", "")),
        "course_id": course["id"],
        "course_code": course["code"],
        "title": item.get("title") or "Namnlös annons",
        "message_html": message_html,
        "message_text": html_to_text(message_html),
        "posted_at": item.get("posted_at"),
        "delayed_post_at": item.get("delayed_post_at"),
        "last_reply_at": item.get("last_reply_at"),
        "url": item.get("html_url") or item.get("url"),
        "api_url": item.get("url"),
        "author": {
            "id": author.get("id"),
            "display_name": author.get("display_name") or item.get("user_name"),
            "html_url": author.get("html_url"),
        },
        "attachments": [attachment_record(value) for value in item.get("attachments", [])],
        "published": item.get("published"),
        "pinned": item.get("pinned"),
        "locked": item.get("locked"),
        "read_state": item.get("read_state"),
        "unread_count": item.get("unread_count"),
    }
    record["content_hash"] = announcement_content_hash(record)
    return record


def sync_announcements(
    path: Path,
    course: dict[str, str],
    incoming: list[dict[str, Any]],
    checked_at: str,
) -> dict[str, Any]:
    existing = load_json(path, {"items": []})
    previous = {
        str(item.get("id")): item
        for item in existing.get("items", [])
        if isinstance(item, dict) and item.get("id") is not None
    }
    current: list[dict[str, Any]] = []
    new_ids: list[str] = []
    changed_ids: list[str] = []
    seen: set[str] = set()

    for source in incoming:
        record = normalize_announcement(source, course)
        key = record["id"]
        if not key:
            continue
        seen.add(key)
        old = previous.get(key)
        record["first_seen_at"] = old.get("first_seen_at", checked_at) if old else checked_at
        record["last_seen_at"] = checked_at
        record["is_current"] = True
        if old is None:
            record["last_changed_at"] = checked_at
            new_ids.append(key)
        elif announcement_content_hash(old) != record["content_hash"]:
            record["last_changed_at"] = checked_at
            changed_ids.append(key)
        else:
            record["last_changed_at"] = old.get("last_changed_at")
        current.append(record)

    missing_ids: list[str] = []
    for key, old in previous.items():
        if key in seen:
            continue
        archived = dict(old)
        archived["is_current"] = False
        archived["missing_since_at"] = old.get("missing_since_at") or checked_at
        current.append(archived)
        missing_ids.append(key)

    current.sort(key=lambda item: (item.get("posted_at") or "", item.get("id") or ""), reverse=True)
    document = {
        "schema_version": 1,
        "course": {key: course[key] for key in ("id", "code", "name", "announcements_url")},
        "last_synced_at": checked_at,
        "items": current,
    }
    write_json_atomic(path, document)
    announcement_dir = path.parent / "announcements"
    for item in current:
        write_text_atomic(announcement_dir / f"{item['id']}.md", render_announcement(item, course))
    return {
        "items": current,
        "new_ids": new_ids,
        "changed_ids": changed_ids,
        "missing_ids": missing_ids,
    }


def render_announcement(item: dict[str, Any], course: dict[str, str]) -> str:
    state = "Aktuell" if item.get("is_current") else "Inte längre med i API-resultatet"
    author = item.get("author", {}).get("display_name") or "Okänd avsändare"
    lines = [
        f"# {item.get('title') or 'Namnlös annons'}",
        "",
        f"- Kurs: {course['name']}",
        f"- Publicerad: {item.get('posted_at') or 'Okänd tid'}",
        f"- Avsändare: {author}",
        f"- Status: {state}",
        f"- Källa: {item.get('url') or course['announcements_url']}",
        "",
        "## Innehåll",
        "",
        item.get("message_text") or "_Annonsen saknar textinnehåll._",
        "",
    ]
    attachments = item.get("attachments") or []
    if attachments:
        lines.extend(["## Bilagor", ""])
        for attachment in attachments:
            label = attachment.get("display_name") or attachment.get("filename") or "Bilaga"
            url = attachment.get("url") or ""
            lines.append(f"- [{escape_markdown(label)}]({url})" if url else f"- {label}")
        lines.append("")
    return "\n".join(lines)


def raw_item_key(item: dict[str, Any]) -> str:
    kind = item.get("plannable_type") or item.get("type") or "item"
    identifier = item.get("plannable_id") or item.get("id")
    return f"{kind}:{identifier}"


def assignment_key(item: dict[str, Any]) -> str:
    return f"assignment:{item.get('id')}"


def prefixed_key(prefix: str, *fields: str) -> Callable[[dict[str, Any]], str]:
    def key(item: dict[str, Any]) -> str:
        values = [str(item.get(field)) for field in fields]
        return f"{prefix}:{':'.join(values)}"

    return key


def submission_key(item: dict[str, Any]) -> str:
    return f"submission:{item.get('course_id')}:{item.get('assignment_id')}"


def graded_submission_key(item: dict[str, Any]) -> str:
    assignment = item.get("assignment") if isinstance(item.get("assignment"), dict) else {}
    course_id = item.get("course_id") or assignment.get("course_id")
    return f"graded-submission:{course_id}:{item.get('assignment_id')}"


def page_key(item: dict[str, Any]) -> str:
    return f"page:{item.get('page_id') or item.get('url') or item.get('page_url')}"


def quiz_key(item: dict[str, Any]) -> str:
    return f"quiz:{item.get('content_id') or item.get('id') or item.get('assignment_id')}"


def missing_submission_key(item: dict[str, Any]) -> str:
    assignment = item.get("assignment") if isinstance(item.get("assignment"), dict) else {}
    course_id = item.get("course_id") or assignment.get("course_id")
    identifier = item.get("assignment_id") or item.get("id") or assignment.get("id")
    return f"missing-submission:{course_id}:{identifier}"


def parallel_transform(
    items: list[dict[str, Any]],
    worker: Callable[[dict[str, Any]], dict[str, Any]],
    max_workers: int = 4,
) -> list[dict[str, Any]]:
    if not items:
        return []
    results: list[dict[str, Any] | None] = [None] * len(items)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_index = {
            executor.submit(worker, item): index for index, item in enumerate(items)
        }
        for future in as_completed(future_to_index):
            index = future_to_index[future]
            try:
                results[index] = future.result()
            except Exception as error:
                fallback = dict(items[index])
                fallback["_detail_error"] = str(error)
                results[index] = fallback
    return [item for item in results if item is not None]


def fetch_modules(client: CanvasClient, course_id: str) -> list[dict[str, Any]]:
    modules = client.get_all(
        f"/api/v1/courses/{course_id}/modules",
        [("include[]", "items"), ("include[]", "content_details"), ("per_page", "100")],
    )
    for module in modules:
        items = module.get("items") if isinstance(module.get("items"), list) else []
        if len(items) < int(module.get("items_count") or 0):
            module["items"] = client.get_all(
                f"/api/v1/courses/{course_id}/modules/{module['id']}/items",
                [("include[]", "content_details"), ("per_page", "100")],
            )
    return modules


def module_items(modules: list[dict[str, Any]], item_type: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    seen: set[str] = set()
    for module in modules:
        for source in module.get("items") or []:
            if source.get("type") != item_type:
                continue
            identifier = str(
                source.get("content_id") or source.get("page_url") or source.get("id")
            )
            if identifier in seen:
                continue
            seen.add(identifier)
            item = dict(source)
            item["_module"] = {
                "id": module.get("id"),
                "name": module.get("name"),
                "position": module.get("position"),
            }
            found.append(item)
    return found


def fetch_files(
    client: CanvasClient, course_id: str, modules: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        files = client.get_all(
            f"/api/v1/courses/{course_id}/files",
            [("include[]", "usage_rights"), ("sort", "updated_at"), ("order", "desc"), ("per_page", "100")],
        )
        return files, {"mode": "course_file_index"}
    except Exception as index_error:
        linked = module_items(modules, "File")

        def get_file(item: dict[str, Any]) -> dict[str, Any]:
            file_id = item.get("content_id")
            detail = client.get_object(f"/api/v1/courses/{course_id}/files/{file_id}")
            detail["_module_item"] = {
                key: item.get(key)
                for key in ("id", "title", "html_url", "content_details", "_module")
            }
            return detail

        files = parallel_transform(linked, get_file)
        return files, {
            "mode": "module_linked_files_fallback",
            "index_unavailable": str(index_error),
        }


def fetch_pages(
    client: CanvasClient, course_id: str, modules: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        page_index = client.get_all(
            f"/api/v1/courses/{course_id}/pages",
            [("sort", "updated_at"), ("order", "desc"), ("per_page", "100")],
        )
        mode = "course_page_index"
        index_error = None
    except Exception as error:
        page_index = module_items(modules, "Page")
        mode = "module_linked_pages_fallback"
        index_error = str(error)

    def get_page(item: dict[str, Any]) -> dict[str, Any]:
        slug = item.get("url") if item.get("page_id") is not None else item.get("page_url")
        if not slug:
            raise RuntimeError("Canvas-sidan saknar sididentifierare")
        detail = client.get_object(
            f"/api/v1/courses/{course_id}/pages/{quote(str(slug), safe='')}"
        )
        detail["body_text"] = html_to_text(detail.get("body"))
        if item.get("_module"):
            detail["_module_item"] = {
                key: item.get(key)
                for key in ("id", "title", "html_url", "content_details", "_module")
            }
        return detail

    pages = parallel_transform(page_index, get_page)
    metadata: dict[str, Any] = {"mode": mode}
    if index_error:
        metadata["index_unavailable"] = index_error
    metadata["detail_errors"] = sum(1 for item in pages if item.get("_detail_error"))
    return pages, metadata


def fetch_quizzes(
    client: CanvasClient,
    course_id: str,
    modules: list[dict[str, Any]],
    assignments: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        quizzes = client.get_all(
            f"/api/v1/courses/{course_id}/quizzes", [("per_page", "100")]
        )
        for quiz in quizzes:
            quiz["description_text"] = html_to_text(quiz.get("description"))
        return quizzes, {"mode": "classic_quizzes_index"}
    except Exception as index_error:
        quizzes = module_items(modules, "Quiz")
        known = {str(item.get("content_id")) for item in quizzes}
        for assignment in assignments:
            if assignment.get("is_quiz_assignment") and str(assignment.get("id")) not in known:
                quiz = dict(assignment)
                quiz["_source"] = "assignment_fallback"
                quizzes.append(quiz)
        return quizzes, {
            "mode": "module_and_assignment_fallback",
            "index_unavailable": str(index_error),
        }


def add_entry_text(entry: dict[str, Any]) -> dict[str, Any]:
    result = dict(entry)
    if "message" in result:
        result["message_text"] = html_to_text(result.get("message"))
    if isinstance(result.get("replies"), list):
        result["replies"] = [
            add_entry_text(reply) for reply in result["replies"] if isinstance(reply, dict)
        ]
    return result


def fetch_full_topic_view(
    client: CanvasClient, context_path: str, topic: dict[str, Any]
) -> dict[str, Any]:
    result = dict(topic)
    result["message_text"] = html_to_text(result.get("message"))
    view = client.get_object(
        f"{context_path}/discussion_topics/{topic['id']}/view",
        [("include_new_entries", "1")],
    )
    if isinstance(view.get("view"), list):
        view["view"] = [
            add_entry_text(entry) for entry in view["view"] if isinstance(entry, dict)
        ]
    if isinstance(view.get("new_entries"), list):
        view["new_entries"] = [
            add_entry_text(entry)
            for entry in view["new_entries"]
            if isinstance(entry, dict)
        ]
    result["full_view"] = view
    return result


def fetch_discussions(
    client: CanvasClient, course_id: str
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    context_path = f"/api/v1/courses/{course_id}"
    topics = client.get_all(
        f"{context_path}/discussion_topics",
        [("include[]", "all_dates"), ("order_by", "recent_activity"), ("per_page", "100")],
    )
    topics = [topic for topic in topics if not topic.get("is_announcement")]

    def get_full_topic(topic: dict[str, Any]) -> dict[str, Any]:
        return fetch_full_topic_view(client, context_path, topic)

    detailed = parallel_transform(topics, get_full_topic)
    restricted = sum(
        1
        for item in detailed
        if item.get("_detail_error") and "403" in str(item.get("_detail_error"))
    )
    detail_errors = sum(1 for item in detailed if item.get("_detail_error")) - restricted
    return detailed, {
        "mode": "full_topic_view",
        "access_restricted_topics": restricted,
        "detail_errors": detail_errors,
    }


def enrich_messages(messages: Any) -> list[dict[str, Any]]:
    if not isinstance(messages, list):
        return []
    result: list[dict[str, Any]] = []
    for source in messages:
        if not isinstance(source, dict):
            continue
        message = dict(source)
        message["body_text"] = html_to_text(message.get("body"))
        if isinstance(message.get("forwarded_messages"), list):
            message["forwarded_messages"] = enrich_messages(message["forwarded_messages"])
        result.append(message)
    return result


def fetch_conversations(client: CanvasClient) -> list[dict[str, Any]]:
    conversations = client.get_all("/api/v1/conversations", [("per_page", "100")])

    def get_conversation(summary: dict[str, Any]) -> dict[str, Any]:
        detail = client.get_object(
            f"/api/v1/conversations/{summary['id']}",
            [("auto_mark_as_read", "false")],
        )
        detail["messages"] = enrich_messages(detail.get("messages"))
        return detail

    return parallel_transform(conversations, get_conversation)


def fetch_groups(
    client: CanvasClient, course_ids: set[str]
) -> list[dict[str, Any]]:
    groups = client.get_all(
        "/api/v1/users/self/groups",
        [("context_type", "Course"), ("include[]", "tabs"), ("per_page", "100")],
    )
    groups = [group for group in groups if str(group.get("course_id")) in course_ids]

    def get_group(group: dict[str, Any]) -> dict[str, Any]:
        result = dict(group)
        group_id = str(group["id"])
        context_path = f"/api/v1/groups/{group_id}"
        result["memberships"] = client.get_all(
            f"/api/v1/groups/{group_id}/memberships", [("per_page", "100")]
        )
        result["users"] = client.get_all(
            f"/api/v1/groups/{group_id}/users", [("per_page", "100")]
        )
        topics = client.get_all(
            f"{context_path}/discussion_topics",
            [
                ("include[]", "all_dates"),
                ("order_by", "recent_activity"),
                ("per_page", "100"),
            ],
        )
        result["discussion_topics"] = parallel_transform(
            topics,
            lambda topic: fetch_full_topic_view(client, context_path, topic),
        )
        result["discussion_metadata"] = {
            "detail_errors": sum(
                1
                for topic in result["discussion_topics"]
                if topic.get("_detail_error")
            )
        }
        return result

    return parallel_transform(groups, get_group)


def fetch_course_status(client: CanvasClient, course_id: str) -> dict[str, Any]:
    course = client.get_object(
        f"/api/v1/courses/{course_id}",
        [
            ("include[]", "syllabus_body"),
            ("include[]", "term"),
            ("include[]", "course_progress"),
            ("include[]", "total_scores"),
            ("include[]", "current_grading_period_scores"),
            ("include[]", "permissions"),
            ("include[]", "teachers"),
            ("include[]", "concluded"),
        ],
    )
    course["syllabus_body_text"] = html_to_text(course.get("syllabus_body"))
    return course


def sync_raw_collection(
    path: Path,
    source_name: str,
    course: dict[str, str],
    incoming: list[dict[str, Any]],
    checked_at: str,
    key_function: Callable[[dict[str, Any]], str],
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    existing = load_json(path, {"items": []})
    previous = {
        str(item.get("key")): item
        for item in existing.get("items", [])
        if isinstance(item, dict) and item.get("key")
    }
    records: list[dict[str, Any]] = []
    new_keys: list[str] = []
    changed_keys: list[str] = []
    seen: set[str] = set()
    for data in incoming:
        key = key_function(data)
        if key.endswith(":None"):
            continue
        seen.add(key)
        content_hash = collection_content_hash(source_name, data)
        old = previous.get(key)
        record = {
            "key": key,
            "first_seen_at": old.get("first_seen_at", checked_at) if old else checked_at,
            "last_seen_at": checked_at,
            "last_changed_at": old.get("last_changed_at") if old else checked_at,
            "content_hash": content_hash,
            "is_current": True,
            "data": data,
        }
        if old is None:
            new_keys.append(key)
        elif collection_content_hash(source_name, old.get("data", {})) != content_hash:
            record["last_changed_at"] = checked_at
            changed_keys.append(key)
        records.append(record)

    for key, old in previous.items():
        if key in seen:
            continue
        archived = dict(old)
        archived["is_current"] = False
        archived["missing_since_at"] = old.get("missing_since_at") or checked_at
        records.append(archived)

    records.sort(key=lambda item: item["key"])
    document = {
        "schema_version": 1,
        "source": source_name,
        "course": {key: course[key] for key in ("id", "code", "name")},
        "last_synced_at": checked_at,
        "items": records,
    }
    if metadata:
        document["metadata"] = metadata
    write_json_atomic(path, document)
    return {
        "items": records,
        "new_keys": new_keys,
        "changed_keys": changed_keys,
        "metadata": metadata or {},
    }


def escape_markdown(value: Any) -> str:
    return str(value or "").replace("[", "\\[").replace("]", "\\]")


def item_title(data: dict[str, Any]) -> str:
    plannable = data.get("plannable") if isinstance(data.get("plannable"), dict) else {}
    return str(
        data.get("plannable_title")
        or data.get("title")
        or data.get("name")
        or plannable.get("title")
        or plannable.get("name")
        or "Namnlös aktivitet"
    )


def item_url(data: dict[str, Any], base_url: str = "") -> str:
    value = str(data.get("html_url") or data.get("url") or "")
    return urljoin(f"{base_url.rstrip('/')}/", value) if value and base_url else value


def item_date(data: dict[str, Any]) -> str | None:
    plannable = data.get("plannable") if isinstance(data.get("plannable"), dict) else {}
    for key in ("plannable_date", "due_at", "todo_date", "start_at"):
        if data.get(key):
            return str(data[key])
        if plannable.get(key):
            return str(plannable[key])
    return None


def local_time_label(value: str | None) -> str:
    parsed = parse_timestamp(value)
    if parsed is None:
        return "utan angivet datum"
    localized = parsed.astimezone()
    return localized.strftime("%Y-%m-%d %H.%M")


def assignment_is_done(data: dict[str, Any]) -> bool:
    submission = data.get("submission") if isinstance(data.get("submission"), dict) else {}
    return bool(
        submission.get("submitted_at")
        or submission.get("workflow_state") in {"submitted", "graded"}
    )


def current_data(result: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not result:
        return []
    return [
        record.get("data", {})
        for record in result.get("items", [])
        if record.get("is_current") and isinstance(record.get("data"), dict)
    ]


def current_count(result: dict[str, Any] | None) -> int:
    return len(current_data(result))


def quantity(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def planner_item_is_actionable(data: dict[str, Any], due: datetime, now: datetime) -> bool:
    kind = str(data.get("plannable_type") or "").casefold()
    plannable = data.get("plannable") if isinstance(data.get("plannable"), dict) else {}
    if kind == "announcement":
        return False
    if kind == "discussion_topic" and not plannable.get("todo_date") and not plannable.get("assignment_id"):
        return False
    if due < now - timedelta(hours=2) and kind not in {"assignment", "quiz", "sub_assignment"}:
        return False
    return True


def is_duplicate_deadline_event(row: dict[str, Any], rows: list[dict[str, Any]]) -> bool:
    if row["kind"] != "calendar_event" or row["due"].year == datetime.max.year:
        return False
    lowered = row["title"].casefold()
    if not any(word in lowered for word in ("deadline", "examination", "inlämning", "omexamination")):
        return False
    return any(
        other["kind"] == "assignment"
        and other["code"] == row["code"]
        and abs((other["due"] - row["due"]).total_seconds()) <= 120
        for other in rows
    )


def render_summary(
    checked_at: str,
    base_url: str,
    courses: list[dict[str, str]],
    results: dict[str, dict[str, Any]],
    global_results: dict[str, dict[str, Any]],
    errors: list[str],
) -> str:
    now = parse_timestamp(checked_at) or utc_now()
    recent_cutoff = now - timedelta(days=45)
    lines = [
        "# Canvas – aktuellt",
        "",
        f"> Senast synkroniserad {now.astimezone():%Y-%m-%d %H.%M %Z}. Canvas är alltid formell källa.",
        "",
        "## Nya eller ändrade annonser",
        "",
    ]
    announcements: list[tuple[str, str, dict[str, Any]]] = []
    for course in courses:
        result = results.get(course["id"], {}).get("announcements")
        if not result:
            continue
        new_ids = set(result["new_ids"])
        changed_ids = set(result["changed_ids"])
        for item in result["items"]:
            posted = parse_timestamp(item.get("posted_at"))
            if item.get("id") in new_ids and (posted is None or posted >= recent_cutoff):
                announcements.append((course["code"], "Ny", item))
            elif item.get("id") in changed_ids:
                announcements.append((course["code"], "Ändrad", item))
    announcements.sort(key=lambda value: value[2].get("posted_at") or "", reverse=True)
    if announcements:
        for course_code, state, item in announcements[:30]:
            title = escape_markdown(item.get("title"))
            url = item.get("url") or ""
            label = f"[{title}]({url})" if url else title
            lines.append(f"- **{state} – {course_code}:** {label} ({local_time_label(item.get('posted_at'))})")
        if len(announcements) > 30:
            lines.append(f"- …och {len(announcements) - 30} ytterligare nya eller ändrade annonser i kursfilerna.")
    else:
        lines.append("- Inga nya eller ändrade annonser sedan föregående synkning.")

    lines.extend(["", "## Varningar: saknade inlämningar", ""])
    missing = current_data(global_results.get("missing_submissions"))
    missing.sort(key=lambda item: item.get("due_at") or "")
    if missing:
        for item in missing[:30]:
            assignment = item.get("assignment") if isinstance(item.get("assignment"), dict) else item
            title = assignment.get("name") or assignment.get("title") or "Namnlös uppgift"
            url = item_url(assignment, base_url)
            label = f"[{escape_markdown(title)}]({url})" if url else escape_markdown(title)
            lines.append(f"- **{local_time_label(assignment.get('due_at'))}:** {label}")
    else:
        lines.append("- Canvas rapporterar inga saknade inlämningar i de bevakade kurserna.")

    lines.extend(["", "## Nyligen bedömt", ""])
    graded = current_data(global_results.get("recently_graded"))
    graded.sort(key=lambda item: item.get("graded_at") or item.get("posted_at") or "", reverse=True)
    if graded:
        for item in graded[:20]:
            assignment = item.get("assignment") if isinstance(item.get("assignment"), dict) else {}
            title = assignment.get("name") or f"Uppgift {item.get('assignment_id')}"
            url = item_url(assignment, base_url) or str(item.get("preview_url") or "")
            grade = item.get("grade") or item.get("score") or "bedömd"
            label = f"[{escape_markdown(title)}]({url})" if url else escape_markdown(title)
            lines.append(f"- **{grade}:** {label} ({local_time_label(item.get('graded_at') or item.get('posted_at'))})")
    else:
        lines.append("- Inga nyligen bedömda inlämningar hittades.")

    lines.extend(["", "## Inlämningsöversikt", ""])
    submission_rows: list[tuple[datetime, str, dict[str, Any]]] = []
    for course in courses:
        for submission in current_data(results.get(course["id"], {}).get("submissions")):
            assignment = (
                submission.get("assignment")
                if isinstance(submission.get("assignment"), dict)
                else {}
            )
            due = parse_timestamp(assignment.get("due_at")) or datetime.max.replace(
                tzinfo=timezone.utc
            )
            submission_rows.append((due, course["code"], submission))
    submission_rows.sort(key=lambda value: value[0])
    if submission_rows:
        for due, code, submission in submission_rows[:40]:
            assignment = submission.get("assignment") or {}
            title = assignment.get("name") or f"Uppgift {submission.get('assignment_id')}"
            url = item_url(assignment, base_url) or str(submission.get("preview_url") or "")
            label = f"[{escape_markdown(title)}]({url})" if url else escape_markdown(title)
            workflow = {
                "unsubmitted": "inte inlämnad",
                "submitted": "inlämnad",
                "graded": "bedömd",
                "pending_review": "väntar på granskning",
            }.get(
                str(submission.get("workflow_state") or ""),
                str(submission.get("workflow_state") or "okänd"),
            )
            flags: list[str] = [workflow]
            if submission.get("missing"):
                flags.append("saknas")
            if submission.get("late"):
                flags.append("sen")
            grade = submission.get("grade")
            score = submission.get("score")
            if grade is not None:
                flags.append(f"betyg {grade}")
            elif score is not None:
                flags.append(f"{score} poäng")
            comments = submission.get("submission_comments") or []
            if comments:
                flags.append(f"{len(comments)} lärarkommentarer")
            due_label = (
                "ingen deadline"
                if due.year == datetime.max.year
                else local_time_label(due.isoformat())
            )
            lines.append(f"- **{due_label} – {code}:** {label} ({', '.join(flags)})")
    else:
        lines.append("- Inga inlämningsposter finns ännu i de bevakade kurserna.")

    lines.extend(["", "## Kursstatus och betyg", ""])
    for course in courses:
        course_data = current_data(results.get(course["id"], {}).get("course"))
        enrollments = current_data(results.get(course["id"], {}).get("enrollments"))
        status_value = course_data[0].get("workflow_state") if course_data else "okänd"
        status = {
            "available": "tillgänglig",
            "completed": "avslutad",
            "unpublished": "opublicerad",
            "deleted": "borttagen",
        }.get(str(status_value), str(status_value))
        term = (
            (course_data[0].get("term") or {}).get("name")
            if course_data
            else None
        )
        enrollment = enrollments[0] if enrollments else {}
        enrollment_value = enrollment.get("enrollment_state") or "okänd"
        enrollment_state = {
            "active": "aktiv",
            "completed": "avslutad",
            "invited": "inbjuden",
            "inactive": "inaktiv",
        }.get(str(enrollment_value), str(enrollment_value))
        score = (
            enrollment.get("computed_current_score")
            if enrollment.get("computed_current_score") is not None
            else enrollment.get("current_score")
        )
        score_label = "inget resultat rapporterat" if score is None else f"{score} %"
        grades = enrollment.get("grades") if isinstance(enrollment.get("grades"), dict) else {}
        grade_url = str(grades.get("html_url") or "")
        score_display = f"[{score_label}]({grade_url})" if grade_url else score_label
        term_label = f", period {term}" if term else ""
        lines.append(
            f"- **{course['code']}:** kurs {status}, registrering {enrollment_state}{term_label}; {score_display}."
        )

    lines.extend(["", "## Mina Canvas-grupper", ""])
    groups = current_data(global_results.get("groups"))
    course_codes = {str(course["id"]): course["code"] for course in courses}
    if global_results.get("groups_stale"):
        lines.append("- Canvas-kontrollen misslyckades; visar senast hämtade lokala gruppuppgifter.")
    if groups:
        for group in sorted(groups, key=lambda item: str(item.get("name") or "")):
            code = course_codes.get(str(group.get("course_id")), "Canvas")
            members = len(group.get("users") or [])
            lines.append(f"- **{code}:** {group.get('name') or 'Namnlös grupp'} ({members} medlemmar)")
    else:
        lines.append("- Du tillhör ännu ingen grupp i de bevakade kurserna.")

    lines.extend(["", "## Oläst kommunikation", ""])
    unread_conversations = [
        item for item in current_data(global_results.get("conversations"))
        if item.get("workflow_state") == "unread"
    ]
    unread_topics: list[tuple[str, dict[str, Any], int]] = []
    for course in courses:
        for topic in current_data(results.get(course["id"], {}).get("discussions")):
            view = topic.get("full_view") if isinstance(topic.get("full_view"), dict) else {}
            unread_count = len(view.get("unread_entries") or [])
            if unread_count:
                unread_topics.append((course["code"], topic, unread_count))
    for group in current_data(global_results.get("groups")):
        code = course_codes.get(str(group.get("course_id")), "Canvas")
        group_label = f"{code}/{group.get('name') or 'grupp'}"
        for topic in group.get("discussion_topics") or []:
            if not isinstance(topic, dict):
                continue
            view = topic.get("full_view") if isinstance(topic.get("full_view"), dict) else {}
            unread_count = len(view.get("unread_entries") or [])
            if unread_count:
                unread_topics.append((group_label, topic, unread_count))
    if unread_conversations or unread_topics:
        for conversation in unread_conversations[:20]:
            subject = conversation.get("subject") or "Meddelande utan ämne"
            lines.append(f"- **Inkorg:** {subject} ({conversation.get('message_count') or len(conversation.get('messages') or [])} meddelanden)")
        for code, topic, count in unread_topics[:20]:
            url = item_url(topic, base_url)
            title = escape_markdown(topic.get("title") or "Diskussion")
            label = f"[{title}]({url})" if url else title
            lines.append(
                f"- **{code}:** {label} ({quantity(count, 'oläst inlägg', 'olästa inlägg')})"
            )
    else:
        lines.append("- Inga olästa diskussionsinlägg hittades.")
    if "conversations" not in global_results:
        lines.append("- Inkorgen ingår inte i denna översikt.")

    lines.extend(["", "## Nytt eller ändrat kursmaterial", ""])
    material_rows: list[tuple[str, str, str, dict[str, Any]]] = []
    source_labels = {
        "modules": "modul",
        "pages": "sida",
        "files": "fil",
        "discussions": "diskussion",
        "quizzes": "quiz",
    }
    for course in courses:
        for source, label in source_labels.items():
            result = results.get(course["id"], {}).get(source)
            if not result:
                continue
            new_keys = set(result.get("new_keys", []))
            changed_keys = set(result.get("changed_keys", []))
            for record in result.get("items", []):
                state = "Ny" if record.get("key") in new_keys else "Ändrad" if record.get("key") in changed_keys else ""
                if state:
                    material_rows.append((course["code"], state, label, record.get("data", {})))
    if material_rows:
        for code, state, label, item in material_rows[:30]:
            title = item_title(item)
            url = item_url(item, base_url)
            display = f"[{escape_markdown(title)}]({url})" if url else escape_markdown(title)
            lines.append(f"- **{state} {label} – {code}:** {display}")
        if len(material_rows) > 30:
            lines.append(f"- …och {len(material_rows) - 30} ytterligare nya eller ändrade objekt i kursfilerna.")
    else:
        lines.append("- Inget kursmaterial har tillkommit eller ändrats sedan föregående synkning.")

    lines.extend(["", "## Att göra enligt Planner", ""])
    planner_rows: list[dict[str, Any]] = []
    planner_urls: set[str] = set()
    for course in courses:
        result = results.get(course["id"], {}).get("planner")
        if not result:
            continue
        for record in result["items"]:
            if not record.get("is_current"):
                continue
            data = record.get("data", {})
            date_value = item_date(data)
            parsed = parse_timestamp(date_value) or datetime.max.replace(tzinfo=timezone.utc)
            if not planner_item_is_actionable(data, parsed, now):
                continue
            url = item_url(data, base_url)
            if url:
                planner_urls.add(url)
            planner_rows.append(
                {
                    "due": parsed,
                    "code": course["code"],
                    "title": item_title(data),
                    "url": url,
                    "kind": str(data.get("plannable_type") or "").casefold(),
                }
            )
    planner_rows = [row for row in planner_rows if not is_duplicate_deadline_event(row, planner_rows)]
    planner_rows.sort(key=lambda value: value["due"])
    if planner_rows:
        for row in planner_rows[:40]:
            due, code, title, url = row["due"], row["code"], row["title"], row["url"]
            label = f"[{escape_markdown(title)}]({url})" if url else escape_markdown(title)
            due_label = "utan angivet datum" if due.year == datetime.max.year else local_time_label(due.isoformat())
            lines.append(f"- **{due_label} – {code}:** {label}")
    else:
        lines.append("- Canvas Planner visar inga ofärdiga aktiviteter i det hämtade intervallet.")

    lines.extend(["", "## Övriga kommande uppgifter", ""])
    assignment_rows: list[tuple[datetime, str, str, str]] = []
    for course in courses:
        result = results.get(course["id"], {}).get("assignments")
        if not result:
            continue
        for record in result["items"]:
            if not record.get("is_current"):
                continue
            data = record.get("data", {})
            if assignment_is_done(data):
                continue
            due_at = data.get("due_at")
            due = parse_timestamp(due_at)
            url = item_url(data, base_url)
            if due is None or due < now - timedelta(days=30) or url in planner_urls:
                continue
            assignment_rows.append((due, course["code"], item_title(data), url))
    assignment_rows.sort(key=lambda value: value[0])
    if assignment_rows:
        for due, code, title, url in assignment_rows[:40]:
            label = f"[{escape_markdown(title)}]({url})" if url else escape_markdown(title)
            lines.append(f"- **{local_time_label(due.isoformat())} – {code}:** {label}")
    else:
        lines.append("- Inga ytterligare odubbletterade uppgifter med kommande datum hittades.")

    lines.extend(
        [
            "",
            "## Synkroniserade datakällor",
            "",
            "| Kurs | Moduler | Sidor | Filer | Diskussioner | Quiz | Inlämningar | Registreringar |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for course in courses:
        course_result = results.get(course["id"], {})
        lines.append(
            f"| {course['code']} | {current_count(course_result.get('modules'))} | "
            f"{current_count(course_result.get('pages'))} | {current_count(course_result.get('files'))} | "
            f"{current_count(course_result.get('discussions'))} | {current_count(course_result.get('quizzes'))} | "
            f"{current_count(course_result.get('submissions'))} | {current_count(course_result.get('enrollments'))} |"
        )
    lines.extend(
        [
            "",
            "Kontodata: "
            f"{quantity(current_count(global_results.get('groups')), 'grupp', 'grupper')}, "
            f"{quantity(current_count(global_results.get('missing_submissions')), 'saknad inlämning', 'saknade inlämningar')}, "
            f"{quantity(current_count(global_results.get('recently_graded')), 'nyligen bedömd', 'nyligen bedömda')}.",
        ]
    )

    if errors:
        lines.extend(["", "## Hämtningsfel", ""])
        lines.extend(f"- {error}" for error in errors)
    lines.append("")
    return "\n".join(lines)


def sync(days: int, inbox: bool) -> dict[str, Any]:
    config = load_configuration()
    client = client_from_config(config)
    base_url = client.base_url
    courses = config["courses"]
    validate_course_registry(courses)
    if str(client.get_object("/api/v1/users/self/profile").get("id")) != config["user_id"]:
        raise RuntimeError("Canvas-kontot stämmer inte med den lokala installationen.")
    now = utc_now()
    checked_at = iso_utc(now)
    start_date = "2000-01-01"
    end_date = (now + timedelta(days=1)).date().isoformat()
    planner_start = (now - timedelta(days=30)).date().isoformat()
    planner_end = (now + timedelta(days=days)).date().isoformat()
    results: dict[str, dict[str, Any]] = {}
    global_results: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    try:
        all_enrollments = client.get_all(
            "/api/v1/users/self/enrollments",
            [
                ("state[]", "active"),
                ("state[]", "completed"),
                ("include[]", "current_points"),
                ("include[]", "current_grading_period_scores"),
                ("per_page", "100"),
            ],
        )
    except Exception as error:
        all_enrollments = []
        errors.append(f"registreringar och betygsöversikt: {error}")

    for course in courses:
        course_id = course["id"]
        output_dir = PROJECT_ROOT / course["output_dir"]
        course_results: dict[str, Any] = {}
        results[course_id] = course_results

        try:
            announcements = client.get_all(
                "/api/v1/announcements",
                [
                    ("context_codes[]", f"course_{course_id}"),
                    ("start_date", start_date),
                    ("end_date", end_date),
                    ("active_only", "true"),
                    ("per_page", "100"),
                ],
            )
            course_results["announcements"] = sync_announcements(
                output_dir / "announcements.json", course, announcements, checked_at
            )
        except Exception as error:  # Continue safely with the other sources/courses.
            errors.append(f"{course['code']} annonser: {error}")

        try:
            planner = client.get_all(
                "/api/v1/planner/items",
                [
                    ("context_codes[]", f"course_{course_id}"),
                    ("start_date", planner_start),
                    ("end_date", planner_end),
                    ("filter", "incomplete_items"),
                    ("per_page", "100"),
                ],
            )
            planner = [item for item in planner if str(item.get("course_id")) == course_id]
            course_results["planner"] = sync_raw_collection(
                output_dir / "planner.json", "Canvas Planner", course, planner,
                checked_at, raw_item_key
            )
        except Exception as error:
            errors.append(f"{course['code']} Planner: {error}")

        try:
            assignments = client.get_all(
                f"/api/v1/courses/{course_id}/assignments",
                [
                    ("include[]", "submission"),
                    ("include[]", "all_dates"),
                    ("order_by", "due_at"),
                    ("per_page", "100"),
                ],
            )
            course_results["assignments"] = sync_raw_collection(
                output_dir / "assignments.json", "Canvas Assignments", course,
                assignments, checked_at, assignment_key
            )
        except Exception as error:
            errors.append(f"{course['code']} uppgifter: {error}")

        assignments_data = current_data(course_results.get("assignments"))

        try:
            modules = fetch_modules(client, course_id)
            course_results["modules"] = sync_raw_collection(
                output_dir / "modules.json",
                "Canvas Modules",
                course,
                modules,
                checked_at,
                prefixed_key("module", "id"),
            )
        except Exception as error:
            modules = []
            errors.append(f"{course['code']} moduler: {error}")

        try:
            submissions = client.get_all(
                f"/api/v1/courses/{course_id}/students/submissions",
                [
                    ("include[]", "submission_comments"),
                    ("include[]", "rubric_assessment"),
                    ("include[]", "assignment"),
                    ("include[]", "group"),
                    ("per_page", "100"),
                ],
            )
            for submission in submissions:
                submission.setdefault("course_id", int(course_id))
            course_results["submissions"] = sync_raw_collection(
                output_dir / "submissions.json",
                "Canvas Submissions",
                course,
                submissions,
                checked_at,
                submission_key,
            )
        except Exception as error:
            errors.append(f"{course['code']} egna inlämningar: {error}")

        try:
            course_status = fetch_course_status(client, course_id)
            course_results["course"] = sync_raw_collection(
                output_dir / "course.json",
                "Canvas Course",
                course,
                [course_status],
                checked_at,
                prefixed_key("course", "id"),
            )
        except Exception as error:
            errors.append(f"{course['code']} kursstatus: {error}")

        if all_enrollments:
            enrollments = [
                item for item in all_enrollments
                if str(item.get("course_id")) == course_id
            ]
            course_results["enrollments"] = sync_raw_collection(
                output_dir / "enrollments.json",
                "Canvas Enrollments",
                course,
                enrollments,
                checked_at,
                prefixed_key("enrollment", "id"),
            )

        try:
            discussions, metadata = fetch_discussions(client, course_id)
            course_results["discussions"] = sync_raw_collection(
                output_dir / "discussions.json",
                "Canvas Discussion Topics",
                course,
                discussions,
                checked_at,
                prefixed_key("discussion", "id"),
                metadata,
            )
            if metadata.get("detail_errors"):
                errors.append(
                    f"{course['code']} diskussioner: {metadata['detail_errors']} trådar saknar fullständigt innehåll"
                )
        except Exception as error:
            errors.append(f"{course['code']} diskussioner: {error}")

        if modules:
            try:
                pages, metadata = fetch_pages(client, course_id, modules)
                course_results["pages"] = sync_raw_collection(
                    output_dir / "pages.json",
                    "Canvas Pages",
                    course,
                    pages,
                    checked_at,
                    page_key,
                    metadata,
                )
                if metadata.get("detail_errors"):
                    errors.append(
                        f"{course['code']} sidor: {metadata['detail_errors']} sidor saknar fullständigt innehåll"
                    )
            except Exception as error:
                errors.append(f"{course['code']} sidor: {error}")

            try:
                files, metadata = fetch_files(client, course_id, modules)
                course_results["files"] = sync_raw_collection(
                    output_dir / "files.json",
                    "Canvas Files",
                    course,
                    files,
                    checked_at,
                    prefixed_key("file", "id"),
                    metadata,
                )
                detail_errors = sum(1 for item in files if item.get("_detail_error"))
                if detail_errors:
                    errors.append(
                        f"{course['code']} filer: {detail_errors} filer saknar fullständig metadata"
                    )
            except Exception as error:
                errors.append(f"{course['code']} filer: {error}")

            try:
                quizzes, metadata = fetch_quizzes(
                    client, course_id, modules, assignments_data
                )
                course_results["quizzes"] = sync_raw_collection(
                    output_dir / "quizzes.json",
                    "Canvas Quizzes",
                    course,
                    quizzes,
                    checked_at,
                    quiz_key,
                    metadata,
                )
            except Exception as error:
                errors.append(f"{course['code']} quiz: {error}")

    course_ids = {str(course["id"]) for course in courses}
    GLOBAL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    try:
        groups = fetch_groups(client, course_ids)
        groups_path = GLOBAL_OUTPUT_DIR / "groups.json"
        global_results["groups"] = sync_raw_collection(
            groups_path,
            "Canvas Groups",
            GLOBAL_CONTEXT,
            groups,
            checked_at,
            prefixed_key("group", "id"),
        )
        group_errors = sum(1 for item in groups if item.get("_detail_error"))
        if group_errors:
            errors.append(f"grupper: {group_errors} grupper saknar medlemsdetaljer")
        group_discussion_errors = sum(
            int((item.get("discussion_metadata") or {}).get("detail_errors") or 0)
            for item in groups
            if isinstance(item.get("discussion_metadata"), dict)
        )
        if group_discussion_errors:
            errors.append(
                f"gruppdiskussioner: {group_discussion_errors} trådar saknar fullständigt innehåll"
            )
    except Exception as error:
        groups_path = GLOBAL_OUTPUT_DIR / "groups.json"
        global_results["groups"] = load_json(groups_path, {"items": []})
        global_results["groups_stale"] = True
        errors.append(f"grupper: {error}")

    try:
        missing_params = [("course_ids[]", course_id) for course_id in sorted(course_ids)]
        missing_params.extend([("include[]", "planner_overrides"), ("per_page", "100")])
        missing = client.get_all(
            "/api/v1/users/self/missing_submissions", missing_params
        )
        missing = [
            item for item in missing
            if str(
                item.get("course_id")
                or (item.get("assignment") or {}).get("course_id")
            ) in course_ids
        ]
        global_results["missing_submissions"] = sync_raw_collection(
            GLOBAL_OUTPUT_DIR / "missing-submissions.json",
            "Canvas Missing Submissions",
            GLOBAL_CONTEXT,
            missing,
            checked_at,
            missing_submission_key,
        )
    except Exception as error:
        errors.append(f"saknade inlämningar: {error}")

    try:
        recently_graded = client.get_all(
            "/api/v1/users/self/graded_submissions",
            [
                ("include[]", "assignment"),
                ("include[]", "submission_comments"),
                ("only_current_enrollments", "true"),
                ("per_page", "100"),
            ],
        )
        recently_graded = [
            item for item in recently_graded
            if str(
                item.get("course_id")
                or (item.get("assignment") or {}).get("course_id")
            ) in course_ids
        ]
        global_results["recently_graded"] = sync_raw_collection(
            GLOBAL_OUTPUT_DIR / "recently-graded.json",
            "Canvas Recently Graded Submissions",
            GLOBAL_CONTEXT,
            recently_graded,
            checked_at,
            graded_submission_key,
        )
    except Exception as error:
        errors.append(f"nyligen bedömt: {error}")

    if inbox:
        try:
            conversations = fetch_conversations(client)
            conversation_errors = sum(1 for item in conversations if item.get("_detail_error"))
            global_results["conversations"] = sync_raw_collection(
                GLOBAL_OUTPUT_DIR / "conversations.json",
                "Canvas Conversations",
                GLOBAL_CONTEXT,
                conversations,
                checked_at,
                prefixed_key("conversation", "id"),
                {"full_threads": True, "auto_mark_as_read": False, "detail_errors": conversation_errors},
            )
            if conversation_errors:
                errors.append(f"Canvas Inkorg: {conversation_errors} trådar saknar fullständigt innehåll")
        except Exception as error:
            errors.append(f"Canvas Inkorg: {error}")

    write_text_atomic(
        SUMMARY_FILE,
        render_summary(checked_at, base_url, courses, results, global_results, errors),
    )
    report = {
        "checked_at": checked_at,
        "courses": {
            course["code"]: {
                "announcements": len(results.get(course["id"], {}).get("announcements", {}).get("items", [])),
                "new_announcements": len(results.get(course["id"], {}).get("announcements", {}).get("new_ids", [])),
                "changed_announcements": len(results.get(course["id"], {}).get("announcements", {}).get("changed_ids", [])),
                "planner_items": sum(
                    1 for item in results.get(course["id"], {}).get("planner", {}).get("items", [])
                    if item.get("is_current")
                ),
                "assignments": sum(
                    1 for item in results.get(course["id"], {}).get("assignments", {}).get("items", [])
                    if item.get("is_current")
                ),
                "modules": current_count(results.get(course["id"], {}).get("modules")),
                "submissions": current_count(results.get(course["id"], {}).get("submissions")),
                "pages": current_count(results.get(course["id"], {}).get("pages")),
                "files": current_count(results.get(course["id"], {}).get("files")),
                "discussions": current_count(results.get(course["id"], {}).get("discussions")),
                "quizzes": current_count(results.get(course["id"], {}).get("quizzes")),
                "enrollments": current_count(results.get(course["id"], {}).get("enrollments")),
            }
            for course in courses
        },
        "account": {
            "groups": current_count(global_results.get("groups")),
            "groups_stale": bool(global_results.get("groups_stale")),
            "missing_submissions": current_count(global_results.get("missing_submissions")),
            "recently_graded": current_count(global_results.get("recently_graded")),
            "conversations": current_count(global_results.get("conversations")) if inbox else None,
        },
        "errors": errors,
        "summary": str(SUMMARY_FILE),
    }
    write_json_atomic(LAST_RUN_FILE, report)
    return report


def read_keys_file(path: Path) -> tuple[str, str]:
    """Read the Canvas key file format without exposing values in errors."""
    try:
        with path.expanduser().open(encoding="utf-8-sig") as file:
            content = file.read(4097)
    except (OSError, UnicodeError):
        raise RuntimeError("Kunde inte läsa den lokala keys.yaml-filen.") from None
    fields = {}
    lines = [
        line.rstrip() for line in content.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    error = "keys.yaml ska ha en canvas-sektion med base_url och access_token."
    if len(content) > 4096 or not lines or lines[0] != "canvas:":
        raise RuntimeError(error)
    for line in lines[1:]:
        match = re.fullmatch(r"[ \t]+(base_url|access_token):[ \t]*(.*)", line)
        if not match:
            raise RuntimeError(error)
        key, value = match.groups()
        if key in fields:
            raise RuntimeError(error)
        if len(value) >= 2 and value[0] in ("'", '"') and value[0] == value[-1]:
            value = value[1:-1]
        if not value or any(char.isspace() or char in ("'", '"') for char in value):
            raise RuntimeError(error)
        fields[key] = value
    if fields.keys() != {"base_url", "access_token"}:
        raise RuntimeError(error)
    try:
        origin = canvas_origin(fields["base_url"])
    except ValueError:
        raise RuntimeError(error) from None
    return origin, fields["access_token"]


def setup(
    renew_token: bool,
    keys_file: Path | None = None,
    selected_ids: list[str] | None = None,
    list_courses: bool = False,
    expected_origin: str = DEFAULT_CANVAS_ORIGIN,
) -> None:
    config = load_configuration() if CONFIG_FILE.exists() else None
    noninteractive = keys_file is not None or selected_ids is not None or list_courses
    if keys_file is not None:
        base_url, token = read_keys_file(keys_file)
        if base_url != canvas_origin(expected_origin):
            raise RuntimeError("Canvas-adressen i filen matchar inte den valda Canvas-adressen.")
        if config and base_url != config["base_url"]:
            raise RuntimeError("Canvas-adressen skiljer sig från den lokala installationens adress.")
    elif config and not renew_token:
        base_url = config["base_url"]
        token = config["access_token"]
    else:
        if noninteractive:
            raise RuntimeError("Ingen sparad Canvas-installation. Ange en lokal keys.yaml-fil först.")
        if config:
            base_url = config["base_url"]
        else:
            base_url = canvas_origin(
                input(f"Canvas startsida [{DEFAULT_CANVAS_ORIGIN}]: ").strip() or DEFAULT_CANVAS_ORIGIN
            )
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                token = getpass.getpass("Canvas API-token (visas inte när du klistrar in): ").strip()
            except getpass.GetPassWarning:
                raise RuntimeError("Öppna en egen lokal terminal och kör setup där.") from None

    client = CanvasClient(base_url, token)
    profile = client.get_object("/api/v1/users/self/profile")
    if not profile.get("id"):
        raise RuntimeError("Canvas returnerade inget konto-ID.")
    user_id = str(profile["id"])
    if config and config["user_id"] != user_id:
        raise RuntimeError("Token tillhör ett annat Canvas-konto än den lokala installationen.")
    available = {}
    for course in client.get_all(
        "/api/v1/courses",
        [("enrollment_type", "student"), ("enrollment_state", "active"), ("per_page", "100")],
    ):
        course_id = str(course.get("id"))
        if not re.fullmatch(r"[0-9]+", course_id) or not course.get("name"):
            continue
        available[course_id] = {
            "id": course_id,
            "name": course["name"],
            "code": course.get("course_code") or course_id,
            "announcements_url": f"{base_url}/courses/{course_id}/announcements",
            "output_dir": f"kurser/{course_id}/CANVAS",
        }
    if not available:
        raise RuntimeError("Canvas hittade inga aktiva studentkurser på det här kontot.")

    previous = [course["id"] for course in config["courses"] if course["id"] in available] if config else []
    if noninteractive:
        if list_courses or selected_ids is None:
            print(json.dumps({"courses": [
                {"id": course["id"], "name": course["name"], "code": course["code"]}
                for course in available.values()
            ], "selected_ids": previous}, ensure_ascii=False))
            return
        selected = list(dict.fromkeys(selected_ids))
        if not selected or any(course_id not in available for course_id in selected):
            raise RuntimeError("Kursvalet innehåller en kurs som inte finns bland studentens aktiva kurser.")
    else:
        print("Välj bland dina aktiva kurser:")
        for course_id, course in available.items():
            print(f"  {course_id}: {course['name']} ({course['code']})")
        default_choice = f" [{', '.join(previous)}]" if previous else ""
        while True:
            choice = input(f"Ange kurs-ID med mellanslag mellan flera{default_choice}: ").replace(",", " ").split()
            selected = list(dict.fromkeys(choice or previous))
            if selected and all(course_id in available for course_id in selected):
                break
            print("Ange minst ett av kurs-ID-numren i listan.")

    courses = [available[course_id] for course_id in selected]
    codes = [course["code"].casefold() for course in courses]
    for course in courses:
        if codes.count(course["code"].casefold()) > 1:
            course["code"] = f"{course['code']} ({course['id']})"
    validate_course_registry(courses)
    write_json_atomic(CONFIG_FILE, {
        "base_url": base_url, "user_id": user_id, "access_token": token, "courses": courses,
    })
    print("Canvas är anslutet. Valda kurser: " + ", ".join(course["name"] for course in courses))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Läs kursinnehåll, kommunikation och studieresultat från Canvas"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    setup_parser = subparsers.add_parser("setup", help="Anslut ditt konto och välj kurser")
    setup_parser.add_argument("--renew-token", action="store_true", help="Ange en ny token för samma konto")
    setup_parser.add_argument("--keys-file", type=Path, help="Importera från en lokal keys.yaml")
    setup_parser.add_argument("--canvas-url", default=DEFAULT_CANVAS_ORIGIN, help="Bekräftad Canvas-adress för filimport")
    course_action = setup_parser.add_mutually_exclusive_group()
    course_action.add_argument("--list-courses", action="store_true", help="Lista aktiva kurser utan att spara")
    course_action.add_argument("--course-id", action="append", help="Spara kursval; upprepa för flera kurser")
    sync_parser = subparsers.add_parser("sync", help="Hämta och spara aktuell Canvas-data")
    sync_parser.add_argument("--days", type=int, default=120, help="Dagar framåt för Planner")
    sync_parser.add_argument("--inbox", action="store_true", help="Hämta även hela Canvas-inkorgen")
    subparsers.add_parser("status", help="Visa senast sparade körningsresultat utan nätverk")
    args = parser.parse_args()

    if args.command == "setup":
        if args.renew_token and (args.keys_file or args.list_courses or args.course_id):
            parser.error("Importera en ny token med --keys-file eller använd --renew-token interaktivt.")
        with exclusive_sync_lock():
            setup(args.renew_token, args.keys_file, args.course_id, args.list_courses, args.canvas_url)
        return
    if args.command == "sync":
        if args.days < 1:
            parser.error("--days måste vara minst 1")
        with exclusive_sync_lock():
            report = sync(args.days, args.inbox)
    else:
        report = load_json(LAST_RUN_FILE, {
            "status": "Ingen synkning har körts ännu.",
            "configured": CONFIG_FILE.is_file(),
        })
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, EOFError, KeyboardInterrupt) as error:
        raise SystemExit(str(error) or "Avbrutet.") from None
