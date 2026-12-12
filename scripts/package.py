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
    check_coupling()
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"## {version}" not in changelog:
        sys.exit(f"error: CHANGELOG.md has no section '## {version}'")
    return version


def check_coupling() -> None:
    """The Claude manifests and the skill dependency repeat values of plugin.json and mcp.json: they must agree."""
    plugin, claude = load("plugin.json"), load(".claude-plugin/plugin.json")
    # description and keywords may be shorter for Claude; everything else that both name is the same fact
    for field in ("name", "author", "homepage", "repository", "license"):
        if plugin.get(field) != claude.get(field):
            sys.exit(f"error: {field} differs between plugin.json and .claude-plugin/plugin.json")
    if not set(claude.get("keywords", [])) <= set(plugin["keywords"]):
        sys.exit("error: .claude-plugin/plugin.json has keywords that plugin.json lacks")
    if claude.get("privacyPolicyUrl") != plugin["extensions"]["com.openai"]["interface"]["privacyPolicyURL"]:
        sys.exit("error: privacy policy URL differs between plugin.json and .claude-plugin/plugin.json")

    listed = load(".claude-plugin/marketplace.json")["plugins"]
    if [(entry["name"], entry["description"]) for entry in listed] != [(claude["name"], claude["description"])]:
        sys.exit("error: .claude-plugin/marketplace.json does not list the plugin with its name and description")

    servers, claude_servers = load("mcp.json")["mcpServers"], load(".mcp.json")["mcpServers"]
    urls = {name: server["url"] for name, server in servers.items()}
    if urls != {name: server["url"] for name, server in claude_servers.items()}:
        sys.exit("error: mcp.json and .mcp.json name different servers or URLs")

    # Skills that need the MCP server declare it in agents/openai.yaml (OpenAI: build/skills)
    for file in sorted((ROOT / "skills").glob("*/agents/openai.yaml")):
        text = file.read_text(encoding="utf-8")
        declared = dict(zip(re.findall(r'^\s+value: "([^"]+)"$', text, re.M), re.findall(r'^\s+url: "([^"]+)"$', text, re.M)))
        if not declared or any(urls.get(name) != url for name, url in declared.items()):
            sys.exit(f"error: {file.relative_to(ROOT).as_posix()} names an MCP server or URL that mcp.json lacks")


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
