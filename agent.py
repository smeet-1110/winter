"""Team task update agent.

Reads recent activity from Smartsheet and Slack, then asks Claude to produce
a digest highlighting status changes, blockers, overdue items, and unanswered
questions. Optionally posts the digest back to Slack.

Usage:
    cp .env.example .env   # fill in tokens and IDs
    pip install -r requirements.txt
    python agent.py
"""

from __future__ import annotations

import os
import sys

import anthropic
from dotenv import load_dotenv

from tools import (
    get_smartsheet_updates,
    list_smartsheet_sheets,
    post_slack_message,
    read_slack_channel,
    read_slack_thread,
)


SYSTEM_PROMPT = """You are a team-task-update agent.

Your job each run:
1. Pull recent (within the configured lookback window) activity from the
   Smartsheet sheets and Slack channels you are given.
2. Cross-reference: tie Slack chatter to specific Smartsheet rows when the
   subject matches.
3. Produce a concise digest grouped under these headings:
     *Status changes*  — rows whose status moved
     *Overdue / at risk*  — rows past due or due soon with no progress
     *Blockers / questions*  — Slack messages that look like blockers or
       unanswered questions about tasks
     *Quiet*  — owners or workstreams with no activity (only if notable)
4. Once the digest is ready, call post_slack_message exactly once to
   deliver it to the configured post channel. Then stop.

Style: Slack mrkdwn. Bullet points. Mention people with their display name.
Skip a section entirely if it has no items rather than writing "none".
Keep it under ~30 lines.
"""


def main() -> int:
    load_dotenv()

    required = [
        "ANTHROPIC_API_KEY",
        "SMARTSHEET_ACCESS_TOKEN",
        "SMARTSHEET_SHEET_IDS",
        "SLACK_BOT_TOKEN",
        "SLACK_READ_CHANNEL_IDS",
        "SLACK_POST_CHANNEL_ID",
    ]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        print(f"Missing env vars: {', '.join(missing)}", file=sys.stderr)
        print("Copy .env.example to .env and fill it in.", file=sys.stderr)
        return 2

    lookback = int(os.environ.get("LOOKBACK_HOURS", "24"))
    sheet_ids = [s.strip() for s in os.environ["SMARTSHEET_SHEET_IDS"].split(",") if s.strip()]
    read_channels = [c.strip() for c in os.environ["SLACK_READ_CHANNEL_IDS"].split(",") if c.strip()]
    post_channel = os.environ["SLACK_POST_CHANNEL_ID"]

    user_message = f"""Produce today's team task update digest.

Lookback window: last {lookback} hours.

Smartsheet sheets to scan:
{chr(10).join(f"  - {sid}" for sid in sheet_ids)}

Slack channels to read for chatter:
{chr(10).join(f"  - {cid}" for cid in read_channels)}

Post the final digest to Slack channel: {post_channel}

Use get_smartsheet_updates for each sheet and read_slack_channel for each
channel. If a Slack message looks like a thread worth expanding (replies > 0
on something blocker-like), call read_slack_thread on it. Then post the
digest. Do not ask me follow-up questions — make reasonable judgment calls.
"""

    client = anthropic.Anthropic()

    runner = client.beta.messages.tool_runner(
        model="claude-opus-4-7",
        max_tokens=16000,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        tools=[
            list_smartsheet_sheets,
            get_smartsheet_updates,
            read_slack_channel,
            read_slack_thread,
            post_slack_message,
        ],
        messages=[{"role": "user", "content": user_message}],
    )

    final = None
    for message in runner:
        final = message
        for block in message.content:
            if block.type == "text" and block.text.strip():
                print(block.text)
            elif block.type == "tool_use":
                print(f"[tool] {block.name}({_short(block.input)})")

    if final and final.usage:
        print(
            f"\n[usage] in={final.usage.input_tokens} "
            f"out={final.usage.output_tokens} "
            f"cache_read={getattr(final.usage, 'cache_read_input_tokens', 0)}"
        )
    return 0


def _short(d: dict) -> str:
    parts = []
    for k, v in d.items():
        s = repr(v)
        parts.append(f"{k}={s[:60]}")
    return ", ".join(parts)


if __name__ == "__main__":
    sys.exit(main())
