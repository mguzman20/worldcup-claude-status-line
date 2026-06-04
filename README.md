# ⚽ World Cup 2026 — Claude Code Status Line

Shows the 2026 FIFA World Cup live in your Claude Code terminal status bar: active matches with live scores, the last finished result, and the next upcoming match — all at once, updated every minute. Works on **macOS, Linux, and Windows**. Requires only **Python 3** (no API key, no pip install).

```
🏆 FIFA World Cup 2026 | 🔴 LIVE ⚽ 🇫🇷 FRA 1-0 🇩🇪 GER 60' | 🏁 DONE 🇧🇷 BRA 2-1 🇦🇷 ARG | ⏭ NEXT 🇪🇸 ESP vs 🇮🇹 ITA in 2h 0m
```

---

## Install

### Option A — Plugin marketplace (recommended)

```
/plugin marketplace add mguzman20/worldcup-claude-status-line
/plugin install worldcup-2026-statusline@worldcup-2026
/worldcup-2026-statusline:setup
```

### Option B — Clone manually

**1. Clone the repo into your Claude skills directory:**

```bash
git clone https://github.com/mguzman20/worldcup-claude-status-line.git ~/.claude/skills/worldcup-2026-statusline
```

**2. Run the setup skill inside Claude Code:**

```
/worldcup-2026-statusline:setup
```

Either way, the setup skill detects your Python interpreter and script path automatically, writes the `statusLine` config to `~/.claude/settings.json`, and shows you a preview. Restart Claude Code and the status bar appears.

---

## What it shows

All available information is shown at once, separated by `|`:

| Segment | When shown | Example |
|---|---|---|
| `🔴 LIVE` | A match is in progress | `🔴 LIVE ⚽ 🇫🇷 FRA 1-0 🇩🇪 GER 60'` |
| `🏁 DONE` | At least one match has been played | `🏁 DONE 🇧🇷 BRA 2-1 🇦🇷 ARG` |
| `⏭ NEXT` | A future match is scheduled | `⏭ NEXT 🇪🇸 ESP vs 🇮🇹 ITA in 2h 0m` |

Multiple live matches are shown side by side: `🔴 LIVE ⚽ 🇧🇷 BRA 1-0 🇦🇷 ARG 45'  |  ⚽ 🇲🇽 MEX 0-0 🇺🇸 USA 45'`

---

## Requirements

- **Python 3.7+** — uses only the standard library (`urllib`, `json`, `ssl`). No `pip install` needed.
  - macOS / Linux: usually pre-installed. Check with `python3 --version`.
  - Windows: install from [python.org](https://www.python.org/) (tick *"Add Python to PATH"*) or `winget install Python.Python.3`.
- **Claude Code** with status line support.

---

## Data source

Uses **[TheSportsDB](https://www.thesportsdb.com/free_sports_api)** — free, no registration, no API key. The public key `3` is documented for open use.

- **League id:** `4429` (FIFA World Cup)
- **Endpoint:** `https://www.thesportsdb.com/api/v1/json/3/eventsseason.php?id=4429&s=2026`

The script caches the response on disk for 60 seconds so the API is never hit more than once per minute regardless of how often the prompt redraws.

---

## Configuration

Environment variables (optional):

| Variable | Default | Description |
|---|---|---|
| `WC_NO_DATA_TEXT` | `⚽ World Cup 2026` | Text shown when no data is available. |

Tunables at the top of `scripts/worldcup_statusline.py`:

| Constant | Default | Description |
|---|---|---|
| `CACHE_TTL_SECONDS` | `60` | How long to cache the API response. |
| `HTTP_TIMEOUT` | `6` | Network timeout in seconds. |
| `MATCH_DURATION_MINUTES` | `150` | How long after kickoff a match is considered live. |

---

## Troubleshooting

- **Blank / only shows `⚽ World Cup 2026`** — test manually:
  ```bash
  python3 ~/.claude/skills/worldcup-2026-statusline/scripts/worldcup_statusline.py < /dev/null
  ```
- **`python3: command not found`** — use `python` instead (Windows), or the full interpreter path.
- **Stale data** — delete the cache file (`claude_worldcup_2026.json` in your temp dir) or lower `CACHE_TTL_SECONDS`.
- **Corporate proxy / TLS** — set `HTTPS_PROXY`; the script uses `urllib` which honors it automatically.

---

## License

MIT. Data © [TheSportsDB](https://www.thesportsdb.com/). Not affiliated with FIFA or TheSportsDB.
