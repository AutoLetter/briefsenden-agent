#!/usr/bin/env python3
"""Check the manifests and build the plugin ZIP for the OpenAI plugin dashboard.

Usage:
    python scripts/package.py              # dist/briefsenden-plugin-<version>.zip
    python scripts/package.py --tag v1.2.0 # also fail if the tag does not match the version
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Only what the OpenAI dashboard reads. Review credentials never go into the ZIP.
INCLUDE = ["plugin.json", "mcp.json", "skills", "assets"]
SKIP = {"__pycache__", ".DS_Store"}
MANIFESTS = ["plugin.json", "mcp.json", ".mcp.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"]


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def check() -> str:
    for path in MANIFESTS:
        load(path)  # raises on invalid JSON
    version = load("plugin.json")["version"]
    claude = load(".claude-plugin/plugin.json")["version"]
    if version != claude:
        sys.exit(f"error: plugin.json has {version}, .claude-plugin/plugin.json has {claude}")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit(f"error: version {version!r} is not semver X.Y.Z")
    onboarding = load("plugin.json")["extensions"]["com.openai"]["onboardingSkill"]
    if not (ROOT / onboarding).is_file():
        sys.exit(f"error: onboardingSkill {onboarding} does not exist")
    for case in load("plugin.json")["extensions"]["com.openai"]["review"]["test_cases"]["positive"]:
        if not isinstance(case.get("tools_triggered"), str):  # ChatGPT rejects arrays: "a, b"
            sys.exit(f"error: tools_triggered must be a string: {case.get('description')}")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"## {version}" not in changelog:
        sys.exit(f"error: CHANGELOG.md has no section '## {version}'")
    return version


def build(version: str) -> Path:
    out = ROOT / "dist" / f"briefsenden-plugin-{version}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for entry in INCLUDE:
            path = ROOT / entry
            files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
            for file in files:
                if SKIP.isdisjoint(file.relative_to(ROOT).parts):
                    zf.write(file, file.relative_to(ROOT).as_posix())
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", help="git tag to compare with the version, e.g. v1.2.0")
    args = parser.parse_args()
    version = check()
    if args.tag and args.tag != f"v{version}":
        sys.exit(f"error: tag {args.tag} does not match version {version}")
    out = build(version)
    print(out.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
