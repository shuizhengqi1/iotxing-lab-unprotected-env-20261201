#!/usr/bin/env python3
"""Fail if a workflow refers to an environment that is not allowlisted
or that lacks required reviewers.

Stdlib only. Intended to run in CI on every pull request that can change
workflow files, and locally before opening that pull request.

Usage:
  python scripts/environment_allowlist_gate.py
  python scripts/environment_allowlist_gate.py --repo owner/name

The allowlist is the environments this shop is allowed to deploy to.
Adding a new production-like name is supposed to be a deliberate change
to this file, not a one-token edit in a deploy workflow.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# Only these names may appear as a GitHub Actions job environment.
# staging is listed so a future staging job can be added on purpose.
ALLOWLIST = ("production", "staging")

# Environments that must have at least one required reviewer.
MUST_HAVE_REVIEWERS = ("production",)

SCALAR_ENV_RE = re.compile(
    r"^[ 	]*environment[ 	]*:[ 	]+['\"]?([^#\n]+?)['\"]?[ 	]*(?:#.*)?$",
    re.MULTILINE,
)
MAPPING_ENV_RE = re.compile(
    r"^[ 	]*environment[ 	]*:[ 	]*(?:#.*)?\n[ 	]+name[ 	]*:[ 	]+['\"]?([^#\n]+?)['\"]?[ 	]*(?:#.*)?$",
    re.MULTILINE,
)


def parse_environment_names(text: str) -> list[str]:
    names: list[str] = []
    for match in SCALAR_ENV_RE.finditer(text):
        raw = match.group(1).strip()
        if raw and raw not in {"|", ">"}:
            names.append(raw)
    for match in MAPPING_ENV_RE.finditer(text):
        raw = match.group(1).strip()
        if raw:
            names.append(raw)
    return names


def workflows(root: Path) -> list[Path]:
    d = root / ".github" / "workflows"
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.suffix in {".yml", ".yaml"})


def environment_reviewers(repo: str, name: str) -> tuple[bool, list[str], str]:
    """Return (exists, reviewer_logins_or_ids, error_or_empty)."""
    proc = subprocess.run(
        ["gh", "api", f"repos/{repo}/environments/{name}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip()
        if "404" in err or "Not Found" in err:
            return False, [], "missing"
        raise RuntimeError(err)
    data = json.loads(proc.stdout)
    reviews = []
    for prot in data.get("protection_rules") or []:
        if prot.get("type") == "required_reviewers":
            for rev in prot.get("reviewers") or []:
                reviewer = rev.get("reviewer") or {}
                reviews.append(reviewer.get("login") or str(reviewer.get("id") or "?"))
    return True, reviews, ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    found: list[tuple[str, str]] = []
    for wf in workflows(root):
        text = wf.read_text(encoding="utf-8")
        for name in parse_environment_names(text):
            found.append((str(wf.relative_to(root)), name))

    errors: list[str] = []
    if not found:
        print("No job environments found in workflows.")
        return 0

    for path, name in found:
        print(f"found {path}: environment={name}")
        if name not in ALLOWLIST:
            errors.append(
                f"{path}: environment {name!r} is not in the allowlist {list(ALLOWLIST)}"
            )

    repo = args.repo
    if not repo:
        errors.append("no --repo or GITHUB_REPOSITORY; cannot check protection rules")
    else:
        needed = {name for _, name in found if name in MUST_HAVE_REVIEWERS}
        for name in needed:
            try:
                exists, reviewers, why = environment_reviewers(repo, name)
            except RuntimeError as exc:
                errors.append(f"environment {name!r}: failed to query: {exc}")
                continue
            if not exists:
                errors.append(
                    f"environment {name!r} does not exist yet ({why}); "
                    "refusing to rely on auto-create"
                )
                continue
            if not reviewers:
                errors.append(
                    f"environment {name!r} has no required reviewers; "
                    "a deploy job would run without approval"
                )
            else:
                print(f"environment {name}: required reviewers={reviewers}")

        for _, name in found:
            if name in ALLOWLIST:
                continue
            try:
                exists, reviewers, why = environment_reviewers(repo, name)
            except RuntimeError as exc:
                print(f"note: environment {name!r} query failed: {exc}")
                continue
            if not exists:
                print(
                    f"note: environment {name!r} does not exist yet; "
                    "GitHub would auto-create it unprotected"
                )
            else:
                print(
                    f"note: environment {name!r} exists, "
                    f"required reviewers={reviewers or 'NONE'}"
                )

    if errors:
        print("GATE FAILED:", file=sys.stderr)
        for e in errors:
            print(f"- {e}", file=sys.stderr)
        return 1
    print("GATE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
