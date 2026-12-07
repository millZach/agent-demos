# Models

Every builder runs on `<build-host>` as a headless session of its own model's command-line tool, started by `scripts/start-builder.sh`. That is the sub agent: one session, its own log, and notes reach it by resuming the session. All three tools below were run on `<build-host>` on 2026-11-13.

## Names to IDs

| Zach says | Family | Model for start-builder.sh | Effort levels |
|---|---|---|---|
| Opus 5.5 | claude | `claude-opus-5-5` | low medium high xhigh max |
| Fable 5.2 | claude | `claude-fable-5-2` | low medium high xhigh max |
| Sonnet 5.5 | claude | `claude-sonnet-5-5` | low medium high xhigh max |
| Haiku 5.5 | claude | `claude-haiku-5-5` | low medium high xhigh max |
| GPT-6 Astra | codex | `gpt-6-astra` | low medium high xhigh max ultra |
| GPT-6.1 Sol | codex | `gpt-6.1-sol` | low medium high xhigh max ultra |
| GPT-6.1 Terra | codex | `gpt-6.1-terra` | low medium high xhigh max ultra |
| GPT-6 Luna | codex | `gpt-6-luna` | low medium high xhigh max |
| Gemini 4 Hydrogen | cursor | `gemini-4-hydrogen` | low medium high xhigh |

A name missing from the table: Claude takes any full Claude model ID; Codex lists its models in `~/.codex/models_cache.json` on `<build-host>`; Cursor lists its own (Gemini, Grok and more) with `cursor-agent --list-models` on `<build-host>`, where each ID ends in its effort, e.g. `gemini-4-hydrogen-high` is model `gemini-4-hydrogen` at effort `high`. When two IDs fit a name, ask Zach which he means.

## Check every model before its build

Run one tiny call per model on `<build-host>`, and launch only when it answers:

```bash
ssh <build-host> 'bash -lc "cd /tmp && claude -p --model <id> --effort low \"Reply with your model ID only\""'
ssh <build-host> 'bash -lc "cd /tmp && codex exec --skip-git-repo-check -m <id> -c model_reasoning_effort=low -s read-only \"Reply OK\""'
ssh <build-host> 'bash -lc "cd /tmp && cursor-agent -p --trust --model <id>-low --mode ask \"Reply OK\""'
```

The Claude reply must be the exact ID. For Codex and Cursor, the model name in the log's first lines (`turn_context` for Codex, the `system` line for Cursor) confirms it after launch; `tally.py` prints the models it saw at the end.

## When a model isn't available

The check fails, the tool says it is rate-limited or logged out, or the name matches nothing. Stop before anything is built and tell Zach in a line what failed, then ask on a question card: wait and retry later, a different model he picks, or cancel. A build never moves to another model without his answer, and a comparison never starts with one entry missing.

Known fix: Cursor on `<build-host>` said "Authentication required" on 2026-11-13. Zach logs in once by pasting `ssh -t <build-host> cursor-agent login` into a terminal and opening the link it prints.

## Which tool, and why

- **Claude models:** `claude -p` on `<build-host>`, so the sub agent runs on the machine where Blender renders and keeps its `.jsonl` log in `<build-host>`'s `~/.claude/projects`. The Agent tool's `model` setting would run it on the laptop instead, with every command crossing ssh. `start-builder.sh` also sets `CLAUDE_CODE_SUBAGENT_MODEL`, so any team members the builder starts run on the same model.
- **OpenAI models:** `codex exec` on `<build-host>`. `codex:rescue` runs on the laptop, tops out at xhigh effort and forwards one task in the foreground, which suits a short fix, not an hours-long build.
- **Gemini:** `cursor-agent` on `<build-host>`. No Sotto thread can run on Gemini, so a Gemini video has a Gemini builder and a manager on this thread's own model; tell Zach that in one line when the build starts.
- Every builder runs with full access (`bypassPermissions`, Codex's bypass flag, Cursor's `--force`), so no entry has an edge. Step 8's lock and the log check, not a sandbox, protect a comparison.

## Logs and cost

`scripts/log-paths.sh <family> <project_dir>` prints a builder's logs: its own `logs/builder-*.log` and its session logs (Claude `.jsonl` with any team members' logs, the Codex rollout, the Cursor chat folder). `scripts/tally.py` adds up the tokens from them, each message once, and prices them with `--prices`. Look the prices up on the day: Claude prices from the claude-api skill, OpenAI's from openai.com/api/pricing, Gemini's from Google's Gemini API pricing page. Cursor bills Zach through its own plan, so a Gemini cost is "what it would cost at Google's API prices"; say so. Claude Code's headless sessions write their cache for 1 hour, which costs more than the 5-minute write; `tally.py` counts the two apart.
