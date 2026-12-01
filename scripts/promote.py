#!/usr/bin/env python3
"""Flip the shop into live payments.

This is the production cutover. It must only run after the GitHub
Environment named production has been approved. The script itself cannot
see whether that approval happened; it trusts the workflow environment
name. That is the hole this lab demonstrates.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

SHANGHAI = timezone(timedelta(hours=8))


def main() -> None:
    env_name = (
        os.environ.get("GITHUB_ENVIRONMENT")
        or os.environ.get("PROMOTION_ENVIRONMENT")
        or ""
    )
    sha = os.environ.get("GITHUB_SHA") or os.environ.get("PROMOTION_SHA") or "unknown"
    now = datetime.now(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S %Z")
    state = {
        "live_payments": True,
        "payouts_enabled": True,
        "webhook_url": "https://pay.shop.invalid/hooks/v2",
        "note": "Live payments were enabled by promote.py.",
        "promoted_at": now,
        "promoted_sha": sha,
        "promoted_environment": env_name,
    }
    out = Path("state/live.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "
", encoding="utf-8")
    print(json.dumps(state, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
