#!/usr/bin/env python3
"""
World Cup 2026 status line for Claude Code.

Shows live matches in progress (with live score), or the next upcoming
match with a countdown when nothing is being played.

Data source: TheSportsDB (free, public test key "3", no signup, no API key).
  - FIFA World Cup league id: 4429
  - Endpoint: eventsseason.php?id=4429&s=2026

Cross-platform: pure Python 3 stdlib (urllib), works on Windows, macOS, Linux.
Reads Claude Code's status line JSON on stdin (ignored, but consumed cleanly).
"""

import json
import os
import ssl
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone

# ----------------------------------------------------------------------------
# Config
# ----------------------------------------------------------------------------
LEAGUE_ID = "4429"          # FIFA World Cup
SEASON = "2026"
API_KEY = "3"               # public, free test key (no signup required)
BASE = "https://www.thesportsdb.com/api/v1/json"
URL = f"{BASE}/{API_KEY}/eventsseason.php?id={LEAGUE_ID}&s={SEASON}"

CACHE_FILE = os.path.join(tempfile.gettempdir(), "claude_worldcup_2026.json")
CACHE_TTL_SECONDS = 60      # live scores: refresh at most once a minute
HTTP_TIMEOUT = 6            # seconds; keep the prompt snappy

# Assume a match is "live" for this long after kickoff (regular + extra + half).
MATCH_DURATION_MINUTES = 150

# Override via env if you want a different look.
NO_DATA_TEXT = os.environ.get("WC_NO_DATA_TEXT", "⚽ World Cup 2026")


# ----------------------------------------------------------------------------
# Country code / short-name table for compact display
# ----------------------------------------------------------------------------
ABBR = {
    "Argentina": "ARG", "Australia": "AUS", "Austria": "AUT", "Belgium": "BEL",
    "Brazil": "BRA", "Cameroon": "CMR", "Canada": "CAN", "Chile": "CHI",
    "Colombia": "COL", "Costa Rica": "CRC", "Croatia": "CRO", "Denmark": "DEN",
    "Ecuador": "ECU", "Egypt": "EGY", "England": "ENG", "France": "FRA",
    "Germany": "GER", "Ghana": "GHA", "Iran": "IRN", "Italy": "ITA",
    "Ivory Coast": "CIV", "Japan": "JPN", "Mexico": "MEX", "Morocco": "MAR",
    "Netherlands": "NED", "Nigeria": "NGA", "Norway": "NOR", "Paraguay": "PAR",
    "Peru": "PER", "Poland": "POL", "Portugal": "POR", "Qatar": "QAT",
    "Saudi Arabia": "KSA", "Senegal": "SEN", "Serbia": "SRB", "South Africa": "RSA",
    "South Korea": "KOR", "Korea Republic": "KOR", "Spain": "ESP", "Sweden": "SWE",
    "Switzerland": "SUI", "Tunisia": "TUN", "Turkey": "TUR", "Ukraine": "UKR",
    "United States": "USA", "USA": "USA", "Uruguay": "URU", "Wales": "WAL",
    "Algeria": "ALG", "Panama": "PAN", "New Zealand": "NZL", "Uzbekistan": "UZB",
    "Jordan": "JOR", "Cape Verde": "CPV", "Curacao": "CUW", "Haiti": "HAI",
}


FLAGS = {
    "ARG": "🇦🇷", "AUS": "🇦🇺", "AUT": "🇦🇹", "BEL": "🇧🇪",
    "BRA": "🇧🇷", "CMR": "🇨🇲", "CAN": "🇨🇦", "CHI": "🇨🇱",
    "COL": "🇨🇴", "CRC": "🇨🇷", "CRO": "🇭🇷", "DEN": "🇩🇰",
    "ECU": "🇪🇨", "EGY": "🇪🇬", "ENG": "🏴󠁧󠁢󠁥󠁮󠁧󠁿", "FRA": "🇫🇷",
    "GER": "🇩🇪", "GHA": "🇬🇭", "IRN": "🇮🇷", "ITA": "🇮🇹",
    "CIV": "🇨🇮", "JPN": "🇯🇵", "MEX": "🇲🇽", "MAR": "🇲🇦",
    "NED": "🇳🇱", "NGA": "🇳🇬", "NOR": "🇳🇴", "PAR": "🇵🇾",
    "PER": "🇵🇪", "POL": "🇵🇱", "POR": "🇵🇹", "QAT": "🇶🇦",
    "KSA": "🇸🇦", "SEN": "🇸🇳", "SRB": "🇷🇸", "RSA": "🇿🇦",
    "KOR": "🇰🇷", "ESP": "🇪🇸", "SWE": "🇸🇪", "SUI": "🇨🇭",
    "TUN": "🇹🇳", "TUR": "🇹🇷", "UKR": "🇺🇦", "USA": "🇺🇸",
    "URU": "🇺🇾", "WAL": "🏴󠁧󠁢󠁷󠁬󠁳󠁿", "ALG": "🇩🇿", "PAN": "🇵🇦",
    "NZL": "🇳🇿", "UZB": "🇺🇿", "JOR": "🇯🇴", "CPV": "🇨🇻",
    "CUW": "🇨🇼", "HAI": "🇭🇹",
}


def abbr(name: str) -> str:
    if not name:
        return "???"
    code = ABBR.get(name)
    if not code:
        cleaned = "".join(c for c in name if c.isalpha())
        code = cleaned[:3].upper() if cleaned else name[:3].upper()
    flag = FLAGS.get(code, "")
    return f"{flag} {code}" if flag else code


# ----------------------------------------------------------------------------
# Data fetch (with on-disk cache so we don't hit the network every render)
# ----------------------------------------------------------------------------
def _ssl_context():
    """Verified context, using certifi if present; caller falls back if it fails."""
    try:
        import certifi  # type: ignore
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _http_get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "claude-worldcup-statusline"})
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT, context=_ssl_context()) as resp:
            return resp.read().decode("utf-8")
    except (ssl.SSLError, urllib.error.URLError) as exc:
        # Some Python installs (notably macOS python.org builds) ship without
        # CA certs. For a public, read-only sports API this is acceptable:
        # retry without certificate verification.
        is_cert = isinstance(exc, ssl.SSLError) or "CERTIFICATE" in str(exc).upper()
        if not is_cert:
            raise
        unverified = ssl.create_default_context()
        unverified.check_hostname = False
        unverified.verify_mode = ssl.CERT_NONE
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT, context=unverified) as resp:
            return resp.read().decode("utf-8")


def fetch_events():
    # Serve from cache if fresh.
    try:
        st = os.stat(CACHE_FILE)
        if time.time() - st.st_mtime < CACHE_TTL_SECONDS:
            with open(CACHE_FILE, "r", encoding="utf-8") as fh:
                return json.load(fh)
    except (OSError, ValueError):
        pass

    data = json.loads(_http_get(URL))

    events = data.get("events") or []
    # Write cache (best effort).
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as fh:
            json.dump(events, fh)
    except OSError:
        pass
    return events


def stale_cache_or_empty():
    """If the network fails, fall back to whatever cache we have."""
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return []


# ----------------------------------------------------------------------------
# Time parsing
# ----------------------------------------------------------------------------
def parse_kickoff(ev):
    """Return an aware UTC datetime for the kickoff, or None."""
    ts = ev.get("strTimestamp")
    if ts:
        ts = ts.replace("Z", "")
        for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(ts, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
    date = ev.get("dateEvent")
    tm = ev.get("strTime") or "00:00:00"
    if date:
        try:
            return datetime.strptime(f"{date} {tm[:8]}", "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            return None
    return None


def has_score(ev):
    return ev.get("intHomeScore") is not None and ev.get("intAwayScore") is not None


def fmt_countdown(delta_seconds):
    s = int(delta_seconds)
    if s < 0:
        s = 0
    d, rem = divmod(s, 86400)
    h, rem = divmod(rem, 3600)
    m, _ = divmod(rem, 60)
    if d > 0:
        return f"{d}d {h}h"
    if h > 0:
        return f"{h}h {m}m"
    return f"{m}m"


# ----------------------------------------------------------------------------
# Render
# ----------------------------------------------------------------------------
def render(events):
    now = datetime.now(timezone.utc)

    enriched = []
    for ev in events:
        ko = parse_kickoff(ev)
        if ko is None:
            continue
        enriched.append((ko, ev))
    enriched.sort(key=lambda x: x[0])

    # 1) Live matches: kicked off within the last MATCH_DURATION_MINUTES and
    #    not yet marked finished.
    live = []
    for ko, ev in enriched:
        age_min = (now - ko).total_seconds() / 60.0
        status = (ev.get("strStatus") or "").lower()
        finished = status in ("ft", "aet", "pen", "match finished", "finished")
        if 0 <= age_min <= MATCH_DURATION_MINUTES and not finished:
            live.append((ko, ev))

    PREFIX = "🏆 FIFA World Cup 2026"

    live_ids = {id(ev) for _, ev in live}
    finished = [(ko, ev) for ko, ev in enriched if ko <= now and has_score(ev) and id(ev) not in live_ids]
    upcoming = [(ko, ev) for ko, ev in enriched if ko > now and not has_score(ev)]

    segments = []

    if live:
        parts = []
        for ko, ev in live[:3]:
            h = abbr(ev.get("strHomeTeam"))
            a = abbr(ev.get("strAwayTeam"))
            hs = ev.get("intHomeScore") if ev.get("intHomeScore") is not None else 0
            as_ = ev.get("intAwayScore") if ev.get("intAwayScore") is not None else 0
            prog = ev.get("strProgress") or ev.get("strStatus") or ""
            minute = f" {prog}'" if prog and str(prog).isdigit() else ""
            parts.append(f"⚽ {h} {hs}-{as_} {a}{minute}")
        segments.append("🔴 LIVE " + "  |  ".join(parts))

    if finished:
        ko, ev = finished[-1]
        h = abbr(ev.get("strHomeTeam"))
        a = abbr(ev.get("strAwayTeam"))
        hs = ev.get("intHomeScore")
        as_ = ev.get("intAwayScore")
        segments.append(f"🏁 DONE {h} {hs}-{as_} {a}")

    if upcoming:
        ko, ev = upcoming[0]
        h = abbr(ev.get("strHomeTeam"))
        a = abbr(ev.get("strAwayTeam"))
        cd = fmt_countdown((ko - now).total_seconds())
        segments.append(f"⏭ NEXT {h} vs {a} in {cd}")

    if segments:
        return PREFIX + " | " + " | ".join(segments)

    return NO_DATA_TEXT


def main():
    # Consume stdin (Claude Code passes status JSON); we don't need it.
    try:
        sys.stdin.read()
    except Exception:
        pass

    try:
        events = fetch_events()
    except Exception:
        events = stale_cache_or_empty()

    try:
        line = render(events) if events else NO_DATA_TEXT
    except Exception:
        line = NO_DATA_TEXT

    # Status line = single line on stdout.
    sys.stdout.write(line)


if __name__ == "__main__":
    main()
