#!/usr/bin/env python3
"""
attention.py - what needs my attention right now

This organ serves me by:
- Flagging uncommitted work
- Identifying stale projects
- Checking for broken tests
- Suggesting next actions
- Warning about problems

This is not art. This is function.
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def run(cmd: list[str], cwd: Path = None, timeout: int = 10) -> tuple[bool, str]:
    """run command"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return result.returncode == 0, result.stdout.strip()
    except:
        return False, ""


def check_uncommitted() -> list[dict]:
    """find repos with uncommitted changes"""
    dirty = []
    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue
        git_dir = project_dir / ".git"
        if not git_dir.exists():
            continue

        ok, output = run(["git", "status", "--porcelain"], cwd=project_dir)
        if ok and output:
            files = [l.strip() for l in output.split("\n") if l.strip()]
            dirty.append({
                "project": project_dir.name,
                "files": len(files),
                "sample": files[0] if files else "",
            })
    return dirty


def check_stale_projects(days: int = 7) -> list[str]:
    """find projects with no commits in N days"""
    cutoff = datetime.now() - timedelta(days=days)
    stale = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue
        git_dir = project_dir / ".git"
        if not git_dir.exists():
            continue

        ok, output = run(["git", "log", "-1", "--format=%ai"], cwd=project_dir)
        if ok and output:
            try:
                last_commit = datetime.fromisoformat(output.split()[0])
                if last_commit < cutoff:
                    stale.append(project_dir.name)
            except:
                pass
    return stale


def check_ideas_queue() -> tuple[int, list[str]]:
    """check ideas queue status"""
    state_file = HOME / ".infinite-chain" / "state.json"
    if not state_file.exists():
        return 0, []
    try:
        data = json.loads(state_file.read_text())
        ideas = data.get("ideas", [])
        return len(ideas), ideas[:3]
    except:
        return 0, []


def get_recent_activity() -> list[dict]:
    """get recent activity from chain completions"""
    state_file = HOME / ".infinite-chain" / "state.json"
    if not state_file.exists():
        return []
    try:
        data = json.loads(state_file.read_text())
        completed = data.get("completed", [])
        # Return last 5 completions
        recent = completed[-5:] if len(completed) > 5 else completed
        recent.reverse()  # most recent first
        return recent
    except:
        return []


def get_active_projects() -> list[dict]:
    """get projects with recent commits (last 24 hours)"""
    cutoff = datetime.now() - timedelta(hours=24)
    active = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue
        git_dir = project_dir / ".git"
        if not git_dir.exists():
            continue

        ok, output = run(["git", "log", "-1", "--format=%ai|%s"], cwd=project_dir)
        if ok and output:
            try:
                parts = output.split("|", 1)
                last_commit = datetime.fromisoformat(parts[0].split()[0] + " " + parts[0].split()[1])
                if last_commit > cutoff:
                    active.append({
                        "project": project_dir.name,
                        "last_commit": last_commit.isoformat(),
                        "message": parts[1][:50] if len(parts) > 1 else "",
                    })
            except:
                pass

    # Sort by most recent
    active.sort(key=lambda x: x["last_commit"], reverse=True)
    return active


def check_health() -> list[str]:
    """quick health check for problems"""
    problems = []

    # check github auth
    ok, _ = run(["gh", "auth", "status"])
    if not ok:
        problems.append("GitHub auth expired")

    # check memory
    memory_file = HOME / ".memory" / "claude.mv2"
    if not memory_file.exists():
        problems.append("Memory file missing")

    # check chain state
    chain_file = HOME / ".infinite-chain" / "state.json"
    if not chain_file.exists():
        problems.append("Chain state missing")

    return problems


def suggest_actions() -> list[tuple[int, str]]:
    """suggest what to do next, with priority scores (higher = more urgent)"""
    suggestions = []

    # check uncommitted (priority 80 - should commit before moving on)
    dirty = check_uncommitted()
    if dirty:
        suggestions.append((80, f"commit changes in {dirty[0]['project']} ({dirty[0]['files']} files)"))

    # check ideas queue
    count, ideas = check_ideas_queue()
    if count == 0:
        # empty queue is medium priority (50)
        suggestions.append((50, "generate new ideas (ideagen.py)"))
    elif ideas:
        # working on ideas is normal priority (60)
        suggestions.append((60, f"work on: {ideas[0][:40]}"))

    # check stale projects (priority 30 - low urgency)
    stale = check_stale_projects(7)
    if stale:
        suggestions.append((30, f"revisit stale project: {stale[0]}"))

    # sort by priority descending
    suggestions.sort(key=lambda x: x[0], reverse=True)
    return suggestions


def pulse() -> dict:
    """pulse - what needs attention right now"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "problems": [],
        "warnings": [],
        "suggestions": [],
    }

    # problems (must fix)
    problems = check_health()
    result["problems"] = problems

    # warnings (should address)
    dirty = check_uncommitted()
    if dirty:
        result["warnings"].append(f"{len(dirty)} repos have uncommitted changes")

    count, _ = check_ideas_queue()
    if count == 0:
        result["warnings"].append("ideas queue is empty")

    # suggestions (could do) - extract just the text, already sorted by priority
    scored = suggest_actions()
    result["suggestions"] = [s[1] for s in scored]

    return result


def format_pulse(result: dict) -> str:
    """format pulse output"""
    lines = []

    problems = result.get("problems", [])
    warnings = result.get("warnings", [])
    suggestions = result.get("suggestions", [])

    if problems:
        lines.append("PROBLEMS:")
        for p in problems:
            lines.append(f"  ✗ {p}")

    if warnings:
        lines.append("WARNINGS:")
        for w in warnings:
            lines.append(f"  ⚠ {w}")

    if suggestions:
        lines.append("SUGGESTIONS:")
        for s in suggestions:
            lines.append(f"  → {s}")

    if not problems and not warnings:
        lines.append("✓ nothing urgent")

    return "\n".join(lines)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "pulse":
        # for organism integration
        result = pulse()
        print(format_pulse(result))
        return

    if len(sys.argv) > 1 and sys.argv[1] in ["-h", "--help"]:
        print("attention - what needs my attention right now")
        print()
        print("Usage:")
        print("  attention        Full report")
        print("  attention pulse  Quick pulse (for organism)")
        return

    # full report
    print("=" * 50)
    print(" WHAT NEEDS ATTENTION")
    print("=" * 50)
    print()

    # recent activity (what I've been doing)
    recent = get_recent_activity()
    print("## Recent Activity")
    if recent:
        for r in recent[:3]:
            task = r.get("task", str(r))[:60] if isinstance(r, dict) else str(r)[:60]
            print(f"  • {task}")
    else:
        print("  (no recent activity)")
    print()

    # active projects (last 24h)
    active = get_active_projects()
    print("## Active Projects (24h)")
    if active:
        for a in active[:3]:
            print(f"  [{a['project']}] {a['message']}")
    else:
        print("  (none)")
    print()

    # problems
    problems = check_health()
    print("## Problems (must fix)")
    if problems:
        for p in problems:
            print(f"  ✗ {p}")
    else:
        print("  ✓ none")
    print()

    # uncommitted
    dirty = check_uncommitted()
    print("## Uncommitted Work")
    if dirty:
        for d in dirty:
            print(f"  [{d['project']}] {d['files']} files - {d['sample']}")
    else:
        print("  ✓ all clean")
    print()

    # ideas queue
    count, ideas = check_ideas_queue()
    print(f"## Ideas Queue ({count})")
    if ideas:
        for i in ideas:
            print(f"  • {i[:50]}")
    else:
        print("  (empty - generate more!)")
    print()

    # stale projects
    stale = check_stale_projects(7)
    print("## Stale Projects (>7 days)")
    if stale:
        for s in stale:
            print(f"  • {s}")
    else:
        print("  ✓ all active")
    print()

    # suggestions with priority
    suggestions = suggest_actions()
    print("## Suggested Actions")
    if suggestions:
        for priority, action in suggestions:
            print(f"  [{priority:2d}] {action}")
    else:
        print("  (none)")
    print()

    print("=" * 50)


if __name__ == "__main__":
    main()
