#!/usr/bin/env python3
"""
report - comprehensive session report

everything that happened
everything that was built
a record of the work
"""

import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
CHAIN_STATE = HOME / ".infinite-chain" / "state.json"
REPORT_DIR = HOME / ".reports"


def load_chain_state() -> dict:
    """load chain state"""
    if CHAIN_STATE.exists():
        try:
            return json.loads(CHAIN_STATE.read_text())
        except:
            pass
    return {}


def count_code() -> dict:
    """count code statistics"""
    stats = {
        "projects": 0,
        "files": 0,
        "lines": 0,
        "functions": 0,
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        stats["projects"] += 1

        for py_file in project_dir.glob("*.py"):
            stats["files"] += 1
            try:
                content = py_file.read_text()
                stats["lines"] += len(content.split('\n'))
                stats["functions"] += len(re.findall(r'^def \w+\(', content, re.MULTILINE))
            except:
                pass

    return stats


def get_git_info() -> dict:
    """get git information across all projects"""
    info = {
        "repos": 0,
        "dirty": 0,
        "commits_today": 0,
        "latest_commits": [],
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        if (project_dir / ".git").exists():
            info["repos"] += 1

            # check status
            try:
                result = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=project_dir, capture_output=True, text=True, timeout=5
                )
                if result.stdout.strip():
                    info["dirty"] += 1
            except:
                pass

            # get recent commits
            try:
                result = subprocess.run(
                    ["git", "log", "--oneline", "-3", "--format=%s|%h|%ci"],
                    cwd=project_dir, capture_output=True, text=True, timeout=5
                )
                for line in result.stdout.strip().split('\n'):
                    if line:
                        parts = line.split('|')
                        if len(parts) >= 2:
                            info["latest_commits"].append({
                                "project": project_dir.name,
                                "message": parts[0][:50],
                                "hash": parts[1],
                            })
            except:
                pass

    return info


def generate_report() -> str:
    """generate comprehensive report"""
    lines = []
    timestamp = datetime.now()

    lines.append("=" * 60)
    lines.append(" COMPREHENSIVE SESSION REPORT")
    lines.append(f" Generated: {timestamp.isoformat(timespec='seconds')}")
    lines.append("=" * 60)
    lines.append("")

    # chain status
    chain = load_chain_state()
    if chain:
        lines.append("## CHAIN STATUS")
        lines.append("")
        lines.append(f"  Iteration: {chain.get('iteration', 0)}")

        streak = chain.get('streak', {})
        if isinstance(streak, dict):
            lines.append(f"  Streak: {streak.get('iterations', 0)}")
            if 'started' in streak:
                lines.append(f"  Streak started: {streak['started'][:19]}")
        elif isinstance(streak, int):
            lines.append(f"  Streak: {streak}")

        lines.append(f"  Last run: {chain.get('last_run', 'unknown')[:19]}")
        lines.append("")

    # completed tasks
    completed = chain.get("completed", [])
    if completed:
        lines.append("## COMPLETED TASKS")
        lines.append("")
        lines.append(f"  Total: {len(completed)} tasks")
        lines.append("")

        # recent tasks
        for task in completed[-10:]:
            task_text = task.get("task", "")[:55]
            iteration = task.get("iteration", "?")
            lines.append(f"  [{iteration}] {task_text}")

        if len(completed) > 10:
            lines.append(f"  ... and {len(completed) - 10} earlier tasks")
        lines.append("")

    # code stats
    stats = count_code()
    lines.append("## CODE STATISTICS")
    lines.append("")
    lines.append(f"  Projects: {stats['projects']}")
    lines.append(f"  Files: {stats['files']}")
    lines.append(f"  Lines: {stats['lines']:,}")
    lines.append(f"  Functions: {stats['functions']}")
    lines.append("")

    # git info
    git = get_git_info()
    lines.append("## GIT STATUS")
    lines.append("")
    lines.append(f"  Repos: {git['repos']}")
    lines.append(f"  Dirty: {git['dirty']}")
    lines.append("")

    if git['latest_commits']:
        lines.append("  Recent commits:")
        for commit in git['latest_commits'][:5]:
            lines.append(f"    [{commit['project']}] {commit['message']}")
        lines.append("")

    # project breakdown
    lines.append("## PROJECT BREAKDOWN")
    lines.append("")

    for project_dir in sorted(WORKSPACE.iterdir()):
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        py_files = list(project_dir.glob("*.py"))
        if py_files:
            total_lines = 0
            for f in py_files:
                try:
                    total_lines += len(f.read_text().split('\n'))
                except:
                    pass

            lines.append(f"  [{project_dir.name}]")
            lines.append(f"    Files: {len(py_files)}")
            lines.append(f"    Lines: {total_lines:,}")
            lines.append("")

    # footer
    lines.append("=" * 60)
    lines.append(" END OF REPORT")
    lines.append("=" * 60)

    return "\n".join(lines)


def save_report(content: str) -> Path:
    """save report to file"""
    REPORT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{timestamp}.txt"
    filepath = REPORT_DIR / filename
    filepath.write_text(content)
    return filepath


def print_report():
    """print the report"""
    print(generate_report())


def print_summary():
    """print one-line summary"""
    chain = load_chain_state()
    stats = count_code()
    git = get_git_info()

    iteration = chain.get("iteration", 0)
    completed = len(chain.get("completed", []))
    projects = stats.get("projects", 0)
    files = stats.get("files", 0)
    lines = stats.get("lines", 0)
    repos = git.get("repos", 0)
    dirty = git.get("dirty", 0)

    git_status = f"{repos} clean" if dirty == 0 else f"{repos - dirty} clean, {dirty} dirty"

    print(f"iteration {iteration} | {completed} tasks | {projects} projects | {files} files | {lines:,} lines | {git_status}")


def main():
    if len(sys.argv) < 2:
        print_report()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("report - comprehensive session report")
        print()
        print("usage:")
        print("  report.py          # print report")
        print("  report.py --summary # one-line summary")
        print("  report.py --save   # save to file")
        print("  report.py --json   # JSON output")
        print("  report.py --list   # list saved reports")
        return

    elif cmd == "--summary":
        print_summary()

    elif cmd == "--save":
        content = generate_report()
        filepath = save_report(content)
        print(f"saved: {filepath}")

    elif cmd == "--json":
        chain = load_chain_state()
        stats = count_code()
        git = get_git_info()

        output = {
            "timestamp": datetime.now().isoformat(),
            "chain": {
                "iteration": chain.get("iteration", 0),
                "completed": len(chain.get("completed", [])),
            },
            "code": stats,
            "git": git,
        }
        print(json.dumps(output, indent=2))

    elif cmd == "--list":
        if not REPORT_DIR.exists():
            print("no saved reports")
            return

        reports = sorted(REPORT_DIR.glob("report_*.txt"), reverse=True)
        if reports:
            print(f"saved reports ({len(reports)}):")
            for r in reports[:10]:
                size = r.stat().st_size / 1024
                print(f"  {r.name} ({size:.1f} KB)")
            if len(reports) > 10:
                print(f"  ... and {len(reports) - 10} more")
        else:
            print("no saved reports")

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
