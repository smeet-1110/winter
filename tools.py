"""Tools the agent uses to read Smartsheet and Slack and post digests."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import smartsheet
from anthropic import beta_tool
from slack_sdk import WebClient


def _smartsheet() -> smartsheet.Smartsheet:
    client = smartsheet.Smartsheet(os.environ["SMARTSHEET_ACCESS_TOKEN"])
    client.errors_as_exceptions(True)
    return client


def _slack() -> WebClient:
    return WebClient(token=os.environ["SLACK_BOT_TOKEN"])


def _cutoff(hours_back: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(hours=hours_back)


@beta_tool
def list_smartsheet_sheets() -> str:
    """List Smartsheet sheets the agent has access to.

    Returns a JSON-ish list of {id, name, modifiedAt} entries. Use this when
    you don't yet know which sheet IDs are relevant.
    """
    sheets = _smartsheet().Sheets.list_sheets(include_all=True).data
    return "\n".join(
        f"{s.id} | {s.name} | modified {s.modified_at}" for s in sheets
    ) or "(no sheets)"


@beta_tool
def get_smartsheet_updates(sheet_id: int, hours_back: int = 24) -> str:
    """Read a Smartsheet sheet and return rows that were modified within the
    lookback window.

    Args:
        sheet_id: Numeric Smartsheet sheet ID.
        hours_back: How many hours back to consider a row "recently updated".

    The output is a compact text table with one line per recently-modified row,
    showing the row's primary column, status / due-date / assignee if present,
    and the modified timestamp. Use this to surface what changed.
    """
    sheet = _smartsheet().Sheets.get_sheet(sheet_id)
    cutoff = _cutoff(hours_back)

    columns_by_id = {c.id: c for c in sheet.columns}
    primary_col_id = next((c.id for c in sheet.columns if c.primary), None)

    def cell_text(row, column_title_substr: str) -> str:
        for cell in row.cells:
            col = columns_by_id.get(cell.column_id)
            if col and column_title_substr.lower() in (col.title or "").lower():
                return str(cell.display_value or cell.value or "").strip()
        return ""

    lines = [f"Sheet: {sheet.name} ({sheet.id})"]
    recent = 0
    for row in sheet.rows:
        if not row.modified_at or row.modified_at < cutoff:
            continue
        recent += 1
        primary = next(
            (
                str(c.display_value or c.value or "")
                for c in row.cells
                if c.column_id == primary_col_id
            ),
            f"row {row.row_number}",
        )
        status = cell_text(row, "status")
        due = cell_text(row, "due") or cell_text(row, "deadline")
        owner = cell_text(row, "assigned") or cell_text(row, "owner")
        lines.append(
            f"- {primary.strip()[:80]}"
            f" | status={status or '-'}"
            f" | due={due or '-'}"
            f" | owner={owner or '-'}"
            f" | modified={row.modified_at.isoformat()}"
        )

    if recent == 0:
        lines.append(f"(no rows modified in the last {hours_back}h)")
    return "\n".join(lines)


@beta_tool
def read_slack_channel(channel_id: str, hours_back: int = 24) -> str:
    """Read recent messages from a Slack channel.

    Args:
        channel_id: Slack channel ID (e.g. "C01234ABCDE").
        hours_back: How many hours of history to fetch.

    Returns one line per message: timestamp, user (display name if resolvable),
    and the text. Threads are not expanded — call read_slack_thread for that.
    """
    slack = _slack()
    oldest = _cutoff(hours_back).timestamp()
    resp = slack.conversations_history(channel=channel_id, oldest=str(oldest), limit=200)

    user_cache: dict[str, str] = {}

    def name(user_id: str | None) -> str:
        if not user_id:
            return "?"
        if user_id in user_cache:
            return user_cache[user_id]
        try:
            info = slack.users_info(user=user_id)
            n = info["user"].get("real_name") or info["user"]["name"]
        except Exception:
            n = user_id
        user_cache[user_id] = n
        return n

    msgs = resp.get("messages", [])
    if not msgs:
        return f"(no messages in last {hours_back}h)"

    lines = []
    for m in reversed(msgs):
        ts = datetime.fromtimestamp(float(m["ts"]), tz=timezone.utc).isoformat()
        text = (m.get("text") or "").replace("\n", " ").strip()
        replies = f" ({m['reply_count']} replies)" if m.get("reply_count") else ""
        lines.append(f"[{ts}] {name(m.get('user'))}: {text[:300]}{replies}")
    return "\n".join(lines)


@beta_tool
def read_slack_thread(channel_id: str, thread_ts: str) -> str:
    """Read all messages in a Slack thread.

    Args:
        channel_id: Channel the thread lives in.
        thread_ts: The parent message timestamp (e.g. "1700000000.123456").
    """
    slack = _slack()
    resp = slack.conversations_replies(channel=channel_id, ts=thread_ts, limit=200)
    msgs = resp.get("messages", [])
    return "\n".join(
        f"{m.get('user', '?')}: {(m.get('text') or '').strip()[:500]}" for m in msgs
    ) or "(empty thread)"


@beta_tool
def post_slack_message(channel_id: str, text: str) -> str:
    """Post a message to a Slack channel. Use this exactly once at the end
    to deliver the digest.

    Args:
        channel_id: Destination channel ID.
        text: Message body. Slack mrkdwn supported (use *bold*, _italic_, `code`).
    """
    resp = _slack().chat_postMessage(channel=channel_id, text=text, mrkdwn=True)
    return f"posted to {channel_id}, ts={resp['ts']}"
