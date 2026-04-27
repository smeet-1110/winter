"""Demo runner for the task update agent.

Replaces the live Smartsheet and Slack tools with in-memory fakes so you can
see the full agent flow without any external credentials. Only requires
ANTHROPIC_API_KEY.

Usage:
    pip install anthropic python-dotenv
    export ANTHROPIC_API_KEY=sk-ant-...
    python demo.py
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone

import anthropic
from anthropic import beta_tool


# --------------------------------------------------------------------------- #
# Fake data — pretend "now" is the time the demo runs                         #
# --------------------------------------------------------------------------- #

NOW = datetime.now(timezone.utc)


def _ago(hours: float) -> str:
    return (NOW - timedelta(hours=hours)).isoformat()


FAKE_SHEETS = {
    "1001": {
        "name": "Q2 Roadmap",
        "rows": [
            {
                "title": "Migrate billing to Stripe v2",
                "status": "In Progress",
                "due": "2026-05-02",
                "owner": "Alice Chen",
                "modified": _ago(3),
            },
            {
                "title": "Refactor auth middleware",
                "status": "Blocked",
                "due": "2026-04-25",
                "owner": "Bob Patel",
                "modified": _ago(8),
            },
            {
                "title": "Customer dashboard redesign",
                "status": "Done",
                "due": "2026-04-20",
                "owner": "Carol Singh",
                "modified": _ago(20),
            },
            {
                "title": "Onboarding email revamp",
                "status": "Not Started",
                "due": "2026-04-22",
                "owner": "David Liu",
                "modified": _ago(72),  # outside 24h window
            },
        ],
    },
    "1002": {
        "name": "Infra & Reliability",
        "rows": [
            {
                "title": "Upgrade Postgres to 16",
                "status": "In Review",
                "due": "2026-05-10",
                "owner": "Eve Nakamura",
                "modified": _ago(2),
            },
            {
                "title": "Reduce p99 API latency",
                "status": "In Progress",
                "due": "2026-04-28",
                "owner": "Bob Patel",
                "modified": _ago(14),
            },
        ],
    },
}


FAKE_SLACK = {
    "C_PLANNING": [
        {
            "ts": _ago(1.5),
            "user": "Alice Chen",
            "text": "Stripe migration is moving — webhooks are wired and I'm testing failure paths now. Should be done by Thu.",
            "replies": 0,
        },
        {
            "ts": _ago(4),
            "user": "Bob Patel",
            "text": "Auth refactor blocked: I need a decision on whether session tokens stay JWT or move to opaque. @Carol thoughts?",
            "replies": 3,
            "thread_ts": "1700000004.000",
        },
        {
            "ts": _ago(9),
            "user": "Carol Singh",
            "text": "Dashboard redesign is shipped. Closing out the row. ",
            "replies": 0,
        },
        {
            "ts": _ago(18),
            "user": "Eve Nakamura",
            "text": "Postgres 16 PR is up, would love a second review before I merge.",
            "replies": 1,
        },
        {
            "ts": _ago(22),
            "user": "Bob Patel",
            "text": "Latency work is in progress but I won't have bandwidth this week if the auth thing isn't unblocked.",
            "replies": 0,
        },
    ],
}


FAKE_THREADS = {
    "1700000004.000": [
        {"user": "Bob Patel", "text": "I need a decision on JWT vs opaque tokens."},
        {"user": "Carol Singh", "text": "Lean opaque — easier to revoke. But check with security."},
        {"user": "Bob Patel", "text": "Pinged security yesterday, no reply yet."},
        {"user": "Alice Chen", "text": "I can chase security tomorrow if still no reply."},
    ]
}


POSTED_MESSAGES: list[tuple[str, str]] = []


# --------------------------------------------------------------------------- #
# Fake tools — same names/signatures as the real ones in tools.py             #
# --------------------------------------------------------------------------- #


@beta_tool
def list_smartsheet_sheets() -> str:
    """List Smartsheet sheets the agent has access to."""
    return "\n".join(
        f"{sid} | {data['name']}" for sid, data in FAKE_SHEETS.items()
    )


@beta_tool
def get_smartsheet_updates(sheet_id: int, hours_back: int = 24) -> str:
    """Read a Smartsheet sheet and return rows modified within the lookback
    window.

    Args:
        sheet_id: Numeric Smartsheet sheet ID.
        hours_back: How many hours back is "recent".
    """
    sheet = FAKE_SHEETS.get(str(sheet_id))
    if not sheet:
        return f"sheet {sheet_id} not found"
    cutoff = NOW - timedelta(hours=hours_back)
    lines = [f"Sheet: {sheet['name']} ({sheet_id})"]
    matched = 0
    for row in sheet["rows"]:
        modified = datetime.fromisoformat(row["modified"])
        if modified < cutoff:
            continue
        matched += 1
        lines.append(
            f"- {row['title']} | status={row['status']}"
            f" | due={row['due']} | owner={row['owner']}"
            f" | modified={row['modified']}"
        )
    if matched == 0:
        lines.append(f"(no rows modified in the last {hours_back}h)")
    return "\n".join(lines)


@beta_tool
def read_slack_channel(channel_id: str, hours_back: int = 24) -> str:
    """Read recent messages from a Slack channel.

    Args:
        channel_id: Slack channel ID.
        hours_back: Hours of history to fetch.
    """
    msgs = FAKE_SLACK.get(channel_id, [])
    if not msgs:
        return f"(no messages in {channel_id})"
    cutoff = NOW - timedelta(hours=hours_back)
    lines = []
    for m in msgs:
        ts = datetime.fromisoformat(m["ts"])
        if ts < cutoff:
            continue
        thread_ref = (
            f" [thread_ts={m['thread_ts']}]" if m.get("thread_ts") else ""
        )
        replies = f" ({m['replies']} replies)" if m.get("replies") else ""
        lines.append(f"[{m['ts']}] {m['user']}: {m['text']}{replies}{thread_ref}")
    return "\n".join(lines) or f"(no recent messages in {channel_id})"


@beta_tool
def read_slack_thread(channel_id: str, thread_ts: str) -> str:
    """Read all messages in a Slack thread.

    Args:
        channel_id: Channel the thread lives in.
        thread_ts: The parent message timestamp.
    """
    thread = FAKE_THREADS.get(thread_ts)
    if not thread:
        return "(thread not found)"
    return "\n".join(f"{m['user']}: {m['text']}" for m in thread)


@beta_tool
def post_slack_message(channel_id: str, text: str) -> str:
    """Post a message to a Slack channel. In demo mode this prints to stdout
    instead of calling Slack.

    Args:
        channel_id: Destination channel.
        text: Message body (Slack mrkdwn).
    """
    POSTED_MESSAGES.append((channel_id, text))
    return f"(demo) would post to {channel_id}, {len(text)} chars"


# --------------------------------------------------------------------------- #
# Run                                                                         #
# --------------------------------------------------------------------------- #


SYSTEM_PROMPT = """You are a team-task-update agent.

Your job each run:
1. Pull recent activity from the Smartsheet sheets and Slack channels you
   are given.
2. Cross-reference: tie Slack chatter to specific Smartsheet rows when the
   subject matches.
3. Produce a concise digest grouped under these headings:
     *Status changes*  — rows whose status moved
     *Overdue / at risk*  — rows past due or due soon
     *Blockers / questions*  — Slack messages that look like blockers or
       unanswered questions about tasks
     *Quiet*  — owners or workstreams with no activity (only if notable)
4. Once the digest is ready, call post_slack_message exactly once to
   deliver it. Then stop.

Style: Slack mrkdwn. Bullet points. Skip a section if it has no items.
Keep it under ~30 lines.
"""


def main() -> int:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Set ANTHROPIC_API_KEY first.", file=sys.stderr)
        return 2

    user_message = """Produce today's team task update digest.

Lookback window: last 24 hours.

Smartsheet sheets to scan: 1001, 1002
Slack channels to read: C_PLANNING
Post the digest to: C_DIGEST

Use get_smartsheet_updates for each sheet and read_slack_channel for each
channel. If a Slack message has replies on something blocker-like, expand it
with read_slack_thread. Then post the digest. Make reasonable judgment calls.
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
            if block.type == "tool_use":
                args = ", ".join(f"{k}={v!r}"[:80] for k, v in block.input.items())
                print(f"  -> {block.name}({args})")

    print("\n" + "=" * 60)
    print("DIGEST that would be posted to Slack")
    print("=" * 60)
    if POSTED_MESSAGES:
        for channel, text in POSTED_MESSAGES:
            print(f"\n[channel: {channel}]\n{text}")
    else:
        print("(agent did not call post_slack_message)")

    if final and final.usage:
        print(
            f"\n[usage] in={final.usage.input_tokens}"
            f" out={final.usage.output_tokens}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
