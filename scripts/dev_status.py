#!/usr/bin/env python3
"""Local runtime status for desk processes (not engineering health, not the duty console).

Bind: 127.0.0.1:9876 (override with DEV_STATUS_PORT).
Probes .local/demo/*.pid plus HTTP/TCP where applicable.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / ".local" / "demo"
HOST = "127.0.0.1"
DEFAULT_PORT = 9876
LOG_TAIL_LINES = 8
LOG_TAIL_CHARS = 2000
HTTP_TIMEOUT = 0.8
TCP_TIMEOUT = 0.3


def _resolve_port() -> int:
    raw = os.environ.get("DEV_STATUS_PORT", str(DEFAULT_PORT))
    try:
        port = int(raw)
    except ValueError:
        print(
            f"DEV_STATUS_PORT must be an integer (got {raw!r}); "
            f"using default {DEFAULT_PORT}.",
            file=sys.stderr,
            flush=True,
        )
        return DEFAULT_PORT
    if not (1 <= port <= 65535):
        print(
            f"DEV_STATUS_PORT must be in 1..65535 (got {port}); "
            f"using default {DEFAULT_PORT}.",
            file=sys.stderr,
            flush=True,
        )
        return DEFAULT_PORT
    return port


PORT = _resolve_port()

# name, pid stem (or None), http url (or None), tcp hosts for postgres-style probe
SERVICES: list[dict[str, Any]] = [
    {
        "name": "api",
        "pid_name": "api",
        "url": "http://127.0.0.1:8000/health",
        "tcp": None,
    },
    {
        "name": "ingest",
        "pid_name": "ingest",
        "url": "http://127.0.0.1:8080/health",
        "tcp": None,
    },
    {
        "name": "web",
        "pid_name": "web",
        "url": "http://127.0.0.1:5173",
        "tcp": None,
    },
    {
        "name": "worker",
        "pid_name": "worker",
        "url": None,
        "tcp": None,
    },
    {
        "name": "sim",
        "pid_name": "sim",
        "url": None,
        "tcp": None,
    },
    {
        "name": "postgres",
        "pid_name": None,
        "url": None,
        "tcp": [("postgres", 5432), ("127.0.0.1", 5432)],
    },
]

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Dev services status</title>
<style>
  :root {
    --ink: #0f172a;
    --muted: #64748b;
    --line: #e2e8f0;
    --bg: #f8fafc;
    --card: #fff;
    --ok: #0f766e;
    --ok-bg: #ccfbf1;
    --bad: #be123c;
    --bad-bg: #ffe4e6;
    --warn: #b45309;
    --warn-bg: #fef3c7;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --ink: #e2e8f0;
      --muted: #94a3b8;
      --line: #1e293b;
      --bg: #0b1220;
      --card: #111827;
      --ok: #5eead4;
      --ok-bg: #134e4a;
      --bad: #fda4af;
      --bad-bg: #4c0519;
      --warn: #fcd34d;
      --warn-bg: #422006;
    }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 15px/1.45 ui-sans-serif, system-ui, sans-serif;
  }
  main { max-width: 52rem; margin: 0 auto; padding: 1.5rem 1.25rem 3rem; }
  h1 { font-size: 1.35rem; margin: 0 0 0.35rem; }
  .meta { color: var(--muted); font-size: 0.9rem; margin-bottom: 1rem; }
  .note {
    padding: 0.6rem 0.8rem;
    border-radius: 6px;
    background: var(--warn-bg);
    color: var(--warn);
    margin-bottom: 1rem;
    font-size: 0.9rem;
  }
  .tiles {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.75rem;
    margin: 1rem 0;
  }
  @media (max-width: 640px) { .tiles { grid-template-columns: 1fr; } }
  .tile {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 0.85rem 1rem;
  }
  .tile .label {
    color: var(--muted);
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .tile .name { font-size: 1.15rem; font-weight: 650; margin: 0.25rem 0; }
  .tile .detail { color: var(--muted); font-size: 0.85rem; }
  .dot {
    display: inline-block;
    min-width: 4.5rem;
    text-align: center;
    font-size: 0.75rem;
    font-weight: 650;
    border-radius: 999px;
    padding: 0.15rem 0.5rem;
  }
  .up { background: var(--ok-bg); color: var(--ok); }
  .down { background: var(--bad-bg); color: var(--bad); }
  .degraded { background: var(--warn-bg); color: var(--warn); }
  h2 {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--muted);
    margin: 1.4rem 0 0.6rem;
  }
  .log {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 0.75rem 1rem;
    margin-bottom: 0.75rem;
  }
  .log .svc { font-weight: 650; margin-bottom: 0.35rem; }
  .log pre {
    margin: 0;
    white-space: pre-wrap;
    word-break: break-word;
    font: 0.78rem/1.4 ui-monospace, SFMono-Regular, Menlo, monospace;
    color: var(--muted);
    max-height: 9rem;
    overflow: auto;
  }
  .err { color: var(--bad); }
</style>
</head>
<body>
<main>
  <h1>Dev services status</h1>
  <p class="meta" id="meta">Loading…</p>
  <p class="note">
    Live local runtime (pid under <code>.local/demo/</code> + HTTP/TCP probes).
    Not engineering health. Worker/sim only show when started via <code>make demo</code>.
  </p>
  <div class="tiles" id="tiles"></div>
  <h2>Recent logs</h2>
  <div id="logs"></div>
</main>
<script>
async function refresh() {
  const meta = document.getElementById("meta");
  const tiles = document.getElementById("tiles");
  const logs = document.getElementById("logs");
  try {
    const res = await fetch("/api/status");
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    meta.textContent = "Updated " + data.generated_at + " · poll every 2s · " + location.origin;
    tiles.innerHTML = "";
    logs.innerHTML = "";
    for (const s of data.services) {
      const tile = document.createElement("div");
      tile.className = "tile";
      const pidBit = s.pid != null
        ? ("pid " + s.pid + (s.pid_alive ? " alive" : " dead"))
        : "no demo pid";
      const httpBit = s.http_ok === null
        ? (s.tcp_ok === null ? "no HTTP probe" : (s.tcp_ok ? "TCP ok" : "TCP fail"))
        : (s.http_ok ? "HTTP ok" : "HTTP fail");
      const link = s.url
        ? '<div class="detail"><a href="' + s.url + '">' + s.url + "</a></div>"
        : "";
      tile.innerHTML =
        '<div class="label"><span class="dot ' + s.status + '">' + s.status + "</span></div>" +
        '<div class="name">' + s.name + "</div>" +
        '<div class="detail">' + pidBit + " · " + httpBit + "</div>" +
        link;
      tiles.appendChild(tile);
      if (s.log_tail) {
        const block = document.createElement("div");
        block.className = "log";
        block.innerHTML =
          '<div class="svc">' + s.name + (s.log ? " · " + s.log : "") + "</div>" +
          "<pre></pre>";
        block.querySelector("pre").textContent = s.log_tail;
        logs.appendChild(block);
      }
    }
    if (!logs.children.length) {
      logs.innerHTML = '<p class="meta">No .local/demo/*.log yet.</p>';
    }
  } catch (e) {
    meta.innerHTML = '<span class="err">Failed to load /api/status: ' + e + "</span>";
  }
}
refresh();
setInterval(refresh, 2000);
</script>
</body>
</html>
"""


def _read_pid(pid_name: str | None) -> int | None:
    if not pid_name:
        return None
    path = DEMO_DIR / f"{pid_name}.pid"
    if not path.is_file():
        return None
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _pid_alive(pid: int | None) -> bool:
    if pid is None:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _http_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=HTTP_TIMEOUT) as resp:
            # 2xx only; urlopen follows redirects, so a healthy probe ends in 2xx.
            return 200 <= getattr(resp, "status", 200) < 300
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def _tcp_ok(hosts: list[tuple[str, int]]) -> bool:
    for host, port in hosts:
        try:
            with socket.create_connection((host, port), timeout=TCP_TIMEOUT):
                return True
        except OSError:
            continue
    return False


def _log_tail(pid_name: str | None) -> tuple[str | None, str | None]:
    if not pid_name:
        return None, None
    path = DEMO_DIR / f"{pid_name}.log"
    if not path.is_file():
        return str(path.relative_to(ROOT)), None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return str(path.relative_to(ROOT)), None
    lines = text.splitlines()
    tail = "\n".join(lines[-LOG_TAIL_LINES:]) if lines else ""
    if len(tail) > LOG_TAIL_CHARS:
        tail = "…\n" + tail[-LOG_TAIL_CHARS:]
    return str(path.relative_to(ROOT)), tail or None


def _derive_status(
    *,
    has_http: bool,
    has_tcp: bool,
    pid_alive: bool,
    http_ok: bool | None,
    tcp_ok: bool | None,
) -> str:
    if has_http:
        if http_ok and pid_alive:
            return "up"
        if http_ok and not pid_alive:
            return "degraded"  # manual make api/web/ingest without demo pid
        if not http_ok and pid_alive:
            return "degraded"
        return "down"
    if has_tcp:
        return "up" if tcp_ok else "down"
    return "up" if pid_alive else "down"


def collect_status() -> dict[str, Any]:
    services: list[dict[str, Any]] = []
    for spec in SERVICES:
        pid = _read_pid(spec["pid_name"])
        pid_alive = _pid_alive(pid)
        url = spec["url"]
        tcp = spec["tcp"]
        http_ok: bool | None = _http_ok(url) if url else None
        tcp_ok: bool | None = _tcp_ok(tcp) if tcp else None
        log_path, log_tail = _log_tail(spec["pid_name"])
        status = _derive_status(
            has_http=url is not None,
            has_tcp=tcp is not None,
            pid_alive=pid_alive,
            http_ok=http_ok,
            tcp_ok=tcp_ok,
        )
        services.append(
            {
                "name": spec["name"],
                "pid": pid,
                "pid_alive": pid_alive,
                "http_ok": http_ok,
                "tcp_ok": tcp_ok,
                "url": url,
                "log": log_path,
                "log_tail": log_tail,
                "status": status,
            }
        )
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "services": services,
    }


class StatusHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        # Quiet by default; probes every 2s would spam the terminal.
        if self.path in ("/", "/api/status"):
            return
        super().log_message(fmt, *args)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/api/status":
            payload = json.dumps(collect_status()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_error(404, "Not found")


def main() -> None:
    try:
        server = ThreadingHTTPServer((HOST, PORT), StatusHandler)
    except OSError as exc:
        print(
            f"Failed to bind http://{HOST}:{PORT}: {exc}\n"
            "Is another status server already running? "
            "Set DEV_STATUS_PORT to a free port and retry.",
            file=sys.stderr,
            flush=True,
        )
        raise SystemExit(1) from None
    print(f"Dev services status: http://{HOST}:{PORT}", flush=True)
    print("Ctrl+C to stop. Worker/sim only reflect make demo pids.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
