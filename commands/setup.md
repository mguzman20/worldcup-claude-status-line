---
description: Configure the World Cup 2026 status line in your Claude Code settings
allowed-tools: Read, Write, Bash(python3:*), Bash(python:*), Bash(node:*), Bash(ls:*), Bash(cat:*), Bash(mkdir:*), Bash(echo:*)
---

Configure the World Cup 2026 status line by writing the `statusLine` block to `~/.claude/settings.json`.

## Steps

### 1. Find the script path

First, determine where `worldcup_statusline.py` is located. Check in order:

1. `${CLAUDE_PLUGIN_ROOT}/scripts/worldcup_statusline.py` (installed as plugin)
2. `~/.claude/skills/worldcup-2026-statusline/scripts/worldcup_statusline.py` (skills dir)
3. `~/.claude/worldcup-claude-status-line/scripts/worldcup_statusline.py` (manual clone)

Use `ls` to check which path exists.

### 2. Find the Python interpreter

Check which Python command is available:
- Try `python3 --version`
- Try `python --version`

Use the first one that works.

### 3. Write the settings

Read `~/.claude/settings.json` (use `{}` if it doesn't exist), add or replace the `statusLine` key, and write it back:

```json
{
  "statusLine": {
    "type": "command",
    "command": "<python_cmd> <script_path>",
    "padding": 1
  }
}
```

Use `node` inline to merge safely without overwriting other settings:

```bash
node -e "
const fs = require('fs');
const os = require('os');
const p = os.homedir() + '/.claude/settings.json';
const s = fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : {};
s.statusLine = { type: 'command', command: '<python_cmd> <script_path>', padding: 1 };
fs.writeFileSync(p, JSON.stringify(s, null, 2));
console.log('Written to ' + p);
"
```

If `node` is not available, use the Write tool to merge manually.

### 4. Verify

Run the script once to confirm it works:

```bash
echo "" | <python_cmd> <script_path>
```

### 5. Report result

Tell the user:
- The full command written to settings.json
- That they need to **restart Claude Code** for the status line to appear
- Show them an example of what it will look like:
  ```
  🏆 FIFA World Cup 2026 | ⏭ NEXT 🇲🇽 MEX vs 🇿🇦 RSA in 7d 21h
  ```
