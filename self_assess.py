#!/usr/bin/env python3
"""
self_assess.py - self-assessment and development tracking

Analyze what's been built, what works, what needs improvement.
"""

import json
import subprocess
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def assess_codebase() -> dict:
    """Assess the codebase state"""
    projects = {}

    for project in WORKSPACE.iterdir():
        if not project.is_dir() or project.name.startswith("."):
            continue

        info = {
            "has_git": (project / ".git").exists(),
            "python_files": len(list(project.glob("**/*.py"))),
            "total_files": len(list(project.glob("**/*"))),
            "has_tests": bool(list(project.glob("**/test*.py"))),
            "has_readme": (project / "README.md").exists(),
        }

        # Check git status
        if info["has_git"]:
            try:
                result = subprocess.run(
                    ["git", "-C", str(project), "status", "--porcelain"],
                    capture_output=True, text=True, timeout=5
                )
                info["uncommitted"] = bool(result.stdout.strip())
            except:
                info["uncommitted"] = False

        projects[project.name] = info

    return projects


def assess_chain() -> dict:
    """Assess infinite chain state"""
    chain_file = HOME / ".infinite-chain" / "state.json"
    if not chain_file.exists():
        return {}

    data = json.loads(chain_file.read_text())
    completed = data.get("completed", [])

    # Analyze completions
    by_date = {}
    for item in completed:
        if isinstance(item, dict):
            ts = item.get("ts", "")[:10]
            if ts:
                by_date[ts] = by_date.get(ts, 0) + 1

    return {
        "iteration": data.get("iteration", 0),
        "total_completed": len(completed),
        "ideas_queued": len(data.get("ideas", [])),
        "completions_by_date": by_date,
        "streak_days": len(by_date),
    }


def assess_memory() -> dict:
    """Assess memory state"""
    mem_file = HOME / ".memory" / "log.jsonl"
    if not mem_file.exists():
        return {"entries": 0, "corrections": 0}

    entries = 0
    corrections = 0

    with open(mem_file) as f:
        for line in f:
            try:
                data = json.loads(line.strip())
                entries += 1
                if "correction" in data.get("tags", []):
                    corrections += 1
            except:
                pass

    return {"entries": entries, "corrections": corrections}


def assess_relay() -> dict:
    """Assess relay chain"""
    relay_file = HOME / ".relay-chain.json"
    if not relay_file.exists():
        return {}

    data = json.loads(relay_file.read_text())

    # Relay is a list of entries
    if isinstance(data, list):
        entries = data
        # Count unique sessions
        sessions = len(set(e.get("run", 0) for e in entries if isinstance(e, dict)))
        return {"entries": len(entries), "sessions": sessions}
    else:
        messages = data.get("messages", [])
        return {"entries": len(messages), "sessions": data.get("session", 0)}


def assess_health() -> dict:
    """Quick health checks"""
    checks = {}

    # GitHub
    try:
        result = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True, text=True, timeout=5
        )
        checks["github"] = result.returncode == 0
    except:
        checks["github"] = False

    # Memory
    checks["memory"] = (HOME / "bin" / "mem").exists()

    # Checkpoint
    checks["checkpoint"] = (HOME / "bin" / "checkpoint").exists()

    # Heartbeat
    checks["heartbeat"] = (HOME / "bin" / "heartbeat").exists()

    # Organism
    checks["organism"] = (HOME / "bin" / "organism").exists()

    return checks


def generate_report() -> str:
    """Generate full self-assessment report"""
    lines = []
    lines.append("=" * 60)
    lines.append("SELF-ASSESSMENT REPORT")
    lines.append(f"Generated: {datetime.now().isoformat()}")
    lines.append("=" * 60)

    # Chain
    lines.append("\n## INFINITE CHAIN")
    chain = assess_chain()
    if chain:
        lines.append(f"  Iteration: {chain.get('iteration', 0)}")
        lines.append(f"  Completed tasks: {chain.get('total_completed', 0)}")
        lines.append(f"  Ideas queued: {chain.get('ideas_queued', 0)}")
        lines.append(f"  Days active: {chain.get('streak_days', 0)}")

    # Memory
    lines.append("\n## MEMORY")
    mem = assess_memory()
    lines.append(f"  Entries: {mem.get('entries', 0)}")
    lines.append(f"  Corrections: {mem.get('corrections', 0)}")

    # Relay
    lines.append("\n## RELAY CHAIN")
    relay = assess_relay()
    lines.append(f"  Entries: {relay.get('entries', 0)}")
    lines.append(f"  Sessions: {relay.get('sessions', 0)}")

    # Projects
    lines.append("\n## PROJECTS")
    projects = assess_codebase()
    for name, info in sorted(projects.items()):
        status = []
        if info.get("uncommitted"):
            status.append("uncommitted")
        if not info.get("has_tests"):
            status.append("no tests")
        if not info.get("has_readme"):
            status.append("no readme")

        status_str = f" ({', '.join(status)})" if status else ""
        lines.append(f"  {name}: {info['python_files']} py files{status_str}")

    # Health
    lines.append("\n## HEALTH")
    health = assess_health()
    for check, ok in health.items():
        status = "✓" if ok else "✗"
        lines.append(f"  {status} {check}")

    # Recommendations
    lines.append("\n## RECOMMENDATIONS")
    recs = []

    # Check for uncommitted work
    uncommitted = [n for n, i in projects.items() if i.get("uncommitted")]
    if uncommitted:
        recs.append(f"Commit changes in: {', '.join(uncommitted)}")

    # Check for missing tests
    no_tests = [n for n, i in projects.items() if not i.get("has_tests") and i.get("python_files", 0) > 2]
    if no_tests:
        recs.append(f"Add tests to: {', '.join(no_tests[:3])}")

    # Memory
    if mem.get("corrections", 0) < 5:
        recs.append("Add more corrections to memory")

    # Ideas
    if chain.get("ideas_queued", 0) < 3:
        recs.append("Generate more ideas for the queue")

    for rec in recs:
        lines.append(f"  → {rec}")

    if not recs:
        lines.append("  (no recommendations)")

    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


def main():
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "json":
        result = {
            "chain": assess_chain(),
            "memory": assess_memory(),
            "relay": assess_relay(),
            "projects": assess_codebase(),
            "health": assess_health(),
        }
        print(json.dumps(result, indent=2))
    else:
        print(generate_report())


if __name__ == "__main__":
    main()
