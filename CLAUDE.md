# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

- Install dependencies: `npm run setup` (wraps `pip install -r requirements.txt`)
- Run live agent: `python agent.py` (requires `.env` with all keys from `.env.example`)
- Run demo with in-memory fakes: `python demo.py` (only `ANTHROPIC_API_KEY` needed)

There is no test suite, linter, or build step configured.

## Architecture

This is a single-shot Claude tool-using agent that produces a team task digest. Each run is one Anthropic `tool_runner` invocation that loops until the model calls `post_slack_message` and stops.

Three-file layout:

- `tools.py` — production tools decorated with `@beta_tool` from the Anthropic SDK. Each tool is a plain Python function; the SDK introspects signatures + docstrings into the tool schema. Tools wrap `smartsheet-python-sdk` and `slack_sdk.WebClient`, reading credentials from environment variables at call time (not import time).
- `agent.py` — entrypoint. Loads `.env`, validates required env vars, builds a user message listing the sheet/channel IDs to scan, then runs `client.beta.messages.tool_runner(...)` with `model="claude-opus-4-7"`, `thinking={"type": "adaptive"}`, and the five tools from `tools.py`. Iterates the runner and prints text/tool-use blocks.
- `demo.py` — self-contained mirror of `agent.py` that redefines the same five tool names against in-memory `FAKE_SHEETS` / `FAKE_SLACK` / `FAKE_THREADS` dicts. Use this to exercise the agent flow without external services. `post_slack_message` here appends to a list and prints at the end instead of calling Slack.

The `SYSTEM_PROMPT` in `agent.py` (and the near-duplicate in `demo.py`) defines the digest contract: four sections (*Status changes*, *Overdue / at risk*, *Blockers / questions*, *Quiet*), Slack mrkdwn formatting, ~30 lines, must end with exactly one `post_slack_message` call. When changing the digest format, update both prompts.

Tool contract conventions: tools return human-readable text (not JSON), one record per line, with `|`-separated fields. The model parses these directly. Cross-referencing Smartsheet rows to Slack messages happens in the model, not in code — tools just surface raw recent activity within a `hours_back` window (default 24, overridable via `LOOKBACK_HOURS`).
