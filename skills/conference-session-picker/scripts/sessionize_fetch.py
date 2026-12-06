# /// script
# requires-python = ">=3.10"
# dependencies = ["lxml"]
# ///
"""Fetch a Sessionize-powered conference schedule, popup descriptions included.

Usage:
    uv run --no-project --with lxml python -I sessionize_fetch.py <event-url-or-sessionize-id> <out-dir>

<event-url-or-sessionize-id> is either the conference's own schedule page (the
script finds the Sessionize embed in it) or the bare Sessionize ID, e.g. m99lhrzd.

Writes into <out-dir> (use a new, empty directory; the downloads are untrusted):
    raw/grid.js, raw/sessions.js   the downloaded embeds
    schedule.json                  one record per grid cell, in grid order
    schedule.md                    the same, readable

Sessionize serves its embeds as document.write('...') JavaScript. The grid
embed ("GridSmart") has rooms and times but not the descriptions shown in the
popups; the list embed ("Sessions") has the descriptions. Both are fetched with
?under=True, which returns the full markup rather than a loader stub, and
joined on data-sessionid.
"""
import json
import re
import shutil
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from lxml import html as LH

UA = "Mozilla/5.0 (X11; Linux x86_64) conference-session-picker"
ID_RE = re.compile(r"sessionize\.com/api/v2/([a-z0-9]+)/view", re.I)


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as e:
        # Some Python builds (e.g. uv-managed Python on NixOS) can't find the
        # system CA bundle. curl usually can.
        if not isinstance(e.reason, ssl.SSLError) or not shutil.which("curl"):
            raise
        r = subprocess.run(["curl", "-sSL", "--max-time", "60", "-A", UA, url],
                           capture_output=True, check=True)
        return r.stdout.decode("utf-8", errors="replace")


def unwrap(js: str) -> str:
    """Concatenate the string payloads of document.write('...') calls."""
    parts = re.findall(r"document\.write\('((?:\\.|[^'\\])*)'\)", js, re.S)
    if not parts:
        return js
    out = []
    for p in parts:
        s = p.encode("utf-8").decode("unicode_escape")
        try:  # unicode_escape reads the UTF-8 bytes as Latin-1; undo that
            s = s.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
        out.append(s)
    return "".join(out)


def text(el, cls: str) -> str:
    nodes = el.xpath(f'.//*[contains(concat(" ", normalize-space(@class), " "), " {cls} ")]')
    return " ".join(re.sub(r"\s+", " ", n.text_content()).strip() for n in nodes).strip()


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    target, out = sys.argv[1], Path(sys.argv[2])
    raw = out / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    if target.startswith("http"):
        m = ID_RE.search(get(target))
        if not m:
            sys.exit("No Sessionize embed found on that page. Not a Sessionize "
                     "event, or the grid is loaded some other way: read it with a browser instead.")
        sid = m.group(1)
    else:
        sid = target
    base = f"https://sessionize.com/api/v2/{sid}/view"

    grid_js = get(f"{base}/GridSmart?under=True")
    sess_js = get(f"{base}/Sessions?under=True")
    (raw / "grid.js").write_text(grid_js, encoding="utf-8")
    (raw / "sessions.js").write_text(sess_js, encoding="utf-8")

    grid = LH.fromstring(unwrap(grid_js) or "<div/>")
    sess = LH.fromstring(unwrap(sess_js) or "<div/>")

    desc = {}
    for d in sess.xpath("//*[@data-sessionid]"):
        t = text(d, "sz-session__description")
        if t:
            desc[d.get("data-sessionid")] = t

    rows = []
    for d in grid.xpath("//div[@data-sessionid]"):
        sid_ = d.get("data-sessionid")
        tz = d.xpath('.//*[contains(@class,"sz-session__time")]/@data-sztz')
        start = end = ""
        if tz:  # e.g. TimeWithDuration|en-US|2026-12-05T15:00:00Z|2026-12-05T16:00:00Z
            f = tz[0].split("|")
            start, end = (f[2] if len(f) > 2 else ""), (f[3] if len(f) > 3 else "")
        rows.append({
            "id": sid_,
            "service": "sz-session--service" in (d.get("class") or ""),
            "room": text(d, "sz-session__room"),
            "time": text(d, "sz-session__time"),
            "start_utc": start,
            "end_utc": end,
            "title": text(d, "sz-session__title"),
            "speakers": text(d, "sz-session__speakers"),
            "description": desc.get(sid_, ""),
        })
    rows.sort(key=lambda r: (r["start_utc"], r["room"]))

    (out / "schedule.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    md = [f"# Schedule (Sessionize {sid})", ""]
    for r in rows:
        md.append(f"## {r['time']} | {r['room']} | {r['title']}")
        if r["speakers"]:
            md.append(f"*{r['speakers']}*")
        if r["description"]:
            md += ["", r["description"]]
        md.append("")
    (out / "schedule.md").write_text("\n".join(md), encoding="utf-8")

    n_desc = sum(1 for r in rows if r["description"])
    n_talks = sum(1 for r in rows if not r["service"])
    print(f"{len(rows)} grid cells, {n_talks} talks, {n_desc} with descriptions -> {out}/schedule.json")
    if n_talks and n_desc < n_talks:
        print("Note: some talks have no description (TBD slots, or the speaker left it blank).")


if __name__ == "__main__":
    main()
