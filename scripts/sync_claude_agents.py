#!/usr/bin/env python3
"""Generate the Claude Code version of the swarm from the same sources as the cloud one.

Writes:
  .claude/agents/<specialist>.md   one subagent per entry in create_specialists.SPECIALISTS
                                   (prompt = prompts/<key>.md, skills = SKILL_OWNERS)
  .claude/commands/deal-desk.md    the coordinator, as the /deal-desk slash command
  .claude/skills/<name>            symlinks to skills/<name> for every mapped skill

The generated files are committed. Edit prompts/ and create_specialists.py, then re-run:
    uv run python scripts/sync_claude_agents.py          # write
    uv run python scripts/sync_claude_agents.py --check  # exit 1 if anything is stale
tests/offline_check.py runs the check.
"""

import json
import os
import sys
from pathlib import Path

os.environ["CRM_MCP_URL"] = ""  # keep the roster text independent of your .env

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import create_coordinator  # noqa: E402
import create_specialists  # noqa: E402
from common import load_prompt  # noqa: E402

MODELS = {"specialist": "sonnet", "fast": "haiku"}
DEFAULT_RFP = "synthetic-data/rfp-acme-corp.md"


def agent_name(key: str) -> str:
    return key.replace("_", "-")


def specialist_file(spec: dict) -> str:
    skills = create_specialists.skills_for(spec["key"])
    front = ["---", f"name: {agent_name(spec['key'])}",
             f"description: {json.dumps(spec['description'])}",
             "tools: Read, Glob, Grep", f"model: {MODELS[spec['role']]}"]
    if skills:
        front += ["skills:", *(f"  - {s}" for s in skills)]
    body = (load_prompt(spec["key"]) +
            "\n\nYou were briefed by the coordinator and cannot see its conversation. Read the "
            "files named in the brief (paths relative to the repository root), then reply "
            "with the report only.")
    return "\n".join(front) + "\n---\n\n" + body + "\n"


def coordinator_file() -> str:
    roster = [f"- {agent_name(s['key'])}: {s['description']}"
              for s in create_specialists.SPECIALISTS]
    system = create_coordinator.build_system(roster, workflows=False, critic=False)
    system = system.replace(create_coordinator.OUTPUTS_DIR, "outputs")
    front = ["---",
             "description: Run the Deal Desk on an RFP: parallel specialists, then a docx and a pitch deck",
             'argument-hint: "[path/to/rfp.md]"',
             "allowed-tools: Read, Glob, Grep, Write, Agent, Skill, "
             "Bash(uv run python scripts/build_docx.py:*), "
             "Bash(python3 skills/deal-deck/scripts/build_deck.py:*), Bash(mkdir:*)",
             "---"]
    kickoff = (f"An RFP has just landed. Run the standard Deal Desk process.\n\n"
               f"RFP: `$ARGUMENTS` (if empty, use `{DEFAULT_RFP}`).\n"
               "Past wins, for Pricing: `synthetic-data/past-wins.json`.\n"
               "Deliverables: `outputs/proposal-response.docx` and `outputs/pitch-deck.html`.\n"
               "Move fast: the RFP deadline is real.")
    return ("\n".join(front) + "\n\n" + kickoff + "\n\n---\n\n" + system + "\n\n" +
            load_prompt("claude_code.coordinator") + "\n")


def wanted() -> dict[Path, str]:
    files = {HERE / ".claude" / "agents" / f"{agent_name(s['key'])}.md": specialist_file(s)
             for s in create_specialists.SPECIALISTS}
    files[HERE / ".claude" / "commands" / "deal-desk.md"] = coordinator_file()
    return files


def skill_links() -> dict[Path, str]:
    return {HERE / ".claude" / "skills" / name: f"../../skills/{name}"
            for name, owners in create_specialists.SKILL_OWNERS.items()
            if owners != ("critic",)}  # the Critic isn't ported


def main(argv: list[str]) -> int:
    check = "--check" in argv
    stale = []
    for path, text in wanted().items():
        if not path.exists() or path.read_text() != text:
            stale.append(str(path.relative_to(HERE)))
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
    for link, target in skill_links().items():
        if not link.is_symlink() or os.readlink(link) != target:
            stale.append(str(link.relative_to(HERE)))
            if not check:
                link.parent.mkdir(parents=True, exist_ok=True)
                if link.is_symlink() or link.exists():
                    link.unlink()
                link.symlink_to(target)
    if check:
        if stale:
            print("stale (run scripts/sync_claude_agents.py): " + ", ".join(stale))
        return 1 if stale else 0
    print(("updated: " + ", ".join(stale)) if stale else "already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
