"""Regression: sidebar header computed height must equal navbar (header) height across breakpoints.

Original mismatch (measured against the live app, pre-fix):

    sidebar header : 71.95px  (16px vertical padding from Bootstrap ``.py-3`` + 3px bottom border)
    navbar header  : 77.00px  (8px vertical padding from ``.py-2`` + 3px bottom border)

Reproduction steps for the original mismatch:
    1. Start the server: ``python -m uvicorn app.main:app --port 8099``
       (env: CMT_USERS, DATABASE_URL, DBF_DIR).
    2. Log in: ``POST /login`` with username=test_admin password=test_pass.
    3. ``GET /`` and read the computed boxes:
       - ``.sidebar-header`` (``class="sidebar-header px-3 py-3 ..."``) -> 71.95px
       - ``header.header``   (``.header-content ... py-2``)          -> 77.00px
    4. Desktop (>992px) leaves ``.py-3`` (16px vertical padding) on the
       sidebar header, while the navbar always uses ``.py-2`` (8px).
       Effective added height: 16+16+3 = 35px vs 8+8+3 = 19px -> ~5px gap.
    5. Fix (t_5656c8eb) pins ``--sidebar-header-height: 77px`` and drops the
       default padding, so both bars compute to 77px -> equal.

Acceptance: fails before the CSS fix, passes after. The measurement below is a
real headless-Chrome ``getComputedStyle`` read at three widths, so it flips
state with the CSS rather than with hard-coded numbers.

Requires Chrome + node (node >=22 exposes a global WebSocket). Skipped when absent.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
STATIC = REPO / "src" / "app" / "static"

# desktop (>=992px), tablet (769-991px), mobile (<=768px)
WIDTHS = (1400, 900, 600)
TOLERANCE_PX = 0.5

_CHROME = Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application" / "chrome.exe"
_NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(
    not _CHROME.is_file() or not _NODE,
    reason="needs Chrome + node (>=22) for headless CDP height measurement",
)

# Drives one headless page over CDP: sets device metrics per width, reads the
# computed heights of .sidebar-header and header.header. Prints JSON to stdout.
_NODE_SCRIPT = r"""
const [, , cdpPort, url, widthsArg] = process.argv;
const widths = widthsArg.split(",").map(Number);
const ver = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json();

function attach(ws) {
  let id = 0;
  const pending = new Map();
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
    }
  });
  return (method, params = {}) =>
    new Promise((resolve, reject) => {
      const mid = ++id;
      pending.set(mid, { resolve, reject });
      ws.send(JSON.stringify({ id: mid, method, params }));
    });
}

const target = await (
  await fetch(`http://127.0.0.1:${cdpPort}/json/new?about:blank`, { method: "PUT" })
).json();
const pageWs = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => pageWs.addEventListener("open", r));
const send = attach(pageWs);
await send("Page.enable");
await send("Runtime.enable");

const out = [];
for (const width of widths) {
  await send("Emulation.setDeviceMetricsOverride", {
    width, height: 900, deviceScaleFactor: 1, mobile: false,
  });
  await send("Page.navigate", { url });
  let ready = false;
  for (let i = 0; i < 120; i++) {
    await new Promise((r) => setTimeout(r, 250));
    const s = await send("Runtime.evaluate", {
      expression: "document.readyState === 'complete' && !!document.querySelector('.sidebar-header') && !!document.querySelector('header.header')",
      returnByValue: true,
    });
    if (s.result.value) { ready = true; break; }
  }
  if (!ready) { out.push({ width, error: "page/elements never ready" }); continue; }
  // fonts are best-effort: never block the measurement on a CDN fetch
  await send("Runtime.evaluate", {
    expression: "Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 3000))])",
    awaitPromise: true, returnByValue: true,
  });
  const { result } = await send("Runtime.evaluate", {
    expression: `(() => {
      const box = (el) => {
        const s = getComputedStyle(el);
        return { height: el.getBoundingClientRect().height, display: s.display,
                 paddingTop: s.paddingTop, paddingBottom: s.paddingBottom,
                 borderBottom: s.borderBottomWidth, cssHeight: s.height };
      };
      return { width: window.innerWidth,
               sidebarHeader: box(document.querySelector('.sidebar-header')),
               navbar: box(document.querySelector('header.header')) };
    })()`,
    returnByValue: true,
  });
  out.push(result.value);
}
console.log(JSON.stringify(out));
pageWs.close();
process.exit(0);
"""

def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def _build_site(tmp_path: Path, html: str) -> Path:
    """Write the rendered page plus a copy of /static so the assets resolve locally."""
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text(html, encoding="utf-8")
    shutil.copytree(STATIC, site / "static")
    return site


def _measure(client, tmp_path: Path) -> list[dict]:
    """Render '/', serve it, and read computed header heights at each breakpoint."""
    resp = client.get("/")
    assert resp.status_code == 200, f"GET / -> {resp.status_code}"
    site = _build_site(tmp_path, resp.text)

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(site), **kwargs)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    http_port = server.server_address[1]

    devtools_port = _free_port()
    script = tmp_path / "measure.mjs"
    script.write_text(_NODE_SCRIPT, encoding="utf-8")
    chrome = subprocess.Popen(
        [str(_CHROME), "--headless=new", "--disable-gpu", "--no-first-run",
         f"--remote-debugging-port={devtools_port}",
         f"--user-data-dir={tmp_path / 'chrome-profile'}", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(40):
            try:
                with socket.create_connection(("127.0.0.1", devtools_port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.25)
        else:
            pytest.fail("Chrome DevTools endpoint never came up")

        proc = subprocess.run(
            [str(_NODE), str(script), str(devtools_port),
             f"http://127.0.0.1:{http_port}/index.html", ",".join(map(str, WIDTHS))],
            capture_output=True, text=True, timeout=180,
        )
        assert proc.returncode == 0, f"node measurement failed:\n{proc.stderr}"
        return json.loads(proc.stdout)
    finally:
        chrome.terminate()
        server.shutdown()

def test_sidebar_header_height_matches_navbar_across_breakpoints(admin_client, tmp_path):
    results = _measure(admin_client, tmp_path)

    mismatches = []
    for r in results:
        assert "error" not in r, f"measurement failed at width {r['width']}: {r['error']}"
        sh, nav = r["sidebarHeader"], r["navbar"]
        assert sh["height"] > 0 and nav["height"] > 0, f"zero-height bar at {r['width']}px"
        if abs(sh["height"] - nav["height"]) > TOLERANCE_PX:
            mismatches.append(
                f"  {r['width']}px: sidebar-header={sh['height']:.2f}px "
                f"(pad {sh['paddingTop']}/{sh['paddingBottom']}, border {sh['borderBottom']}) "
                f"!= navbar={nav['height']:.2f}px "
                f"(pad {nav['paddingTop']}/{nav['paddingBottom']}, border {nav['borderBottom']})"
            )

    assert not mismatches, (
        "sidebar header height != navbar height across breakpoints:\n"
        + "\n".join(mismatches)
    )