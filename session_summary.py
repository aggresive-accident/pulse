#!/usr/bin/env python3
"""
session_summary - generates a summary of what was built during a session

looks at:
- completed tasks in the chain
- git commits across projects
- file modification times
- code line counts

produces a report of the session's work
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
CHAIN_STATE = HOME / ".infinite-chain" / "state.json"

PROJECTS = [
    "murmur", "selfsame", "witness", "relay",
    "manifesto", "pulse", "strange-loops", "voice", "opus"
]


def load_chain_state() -> dict:
    """load chain state"""
    if not CHAIN_STATE.exists():
        return {}
    try:
        return json.loads(CHAIN_STATE.read_text())
    except:
        return {}


def get_recent_completed(hours: float = 24.0) -> list:
    """get tasks completed in the last N hours"""
    state = load_chain_state()
    completed = state.get("completed", [])

    cutoff = datetime.now() - timedelta(hours=hours)
    recent = []

    for task in completed:
        try:
            completed_at = datetime.fromisoformat(task["completed_at"])
            if completed_at > cutoff:
                recent.append(task)
        except:
            pass

    return recent


def get_recent_commits(project: str, hours: float = 24.0) -> list:
    """get git commits from a project in the last N hours"""
    project_path = WORKSPACE / project
    if not project_path.exists():
        return []

    since = datetime.now() - timedelta(hours=hours)
    since_str = since.strftime("%Y-%m-%d %H:%M:%S")

    try:
        result = subprocess.run(
            ["git", "log", f"--since={since_str}", "--oneline", "--no-walk", "HEAD"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode != 0:
            return []

        commits = []
        for line in result.stdout.strip().split("\n"):
            if line:
                commits.append({"project": project, "commit": line})
        return commits
    except:
        return []


def get_recently_modified_files(hours: float = 24.0) -> list:
    """find files modified in the last N hours"""
    cutoff = datetime.now() - timedelta(hours=hours)
    cutoff_ts = cutoff.timestamp()

    modified = []

    for project in PROJECTS:
        project_path = WORKSPACE / project
        if not project_path.exists():
            continue

        for py_file in project_path.glob("**/*.py"):
            if ".git" in str(py_file):
                continue
            try:
                mtime = py_file.stat().st_mtime
                if mtime > cutoff_ts:
                    modified.append({
                        "path": str(py_file.relative_to(WORKSPACE)),
                        "modified": datetime.fromtimestamp(mtime).isoformat(),
                        "lines": len(py_file.read_text().split("\n"))
                    })
            except:
                pass

    # sort by modification time
    modified.sort(key=lambda x: x["modified"], reverse=True)
    return modified


def count_lines_changed(hours: float = 24.0) -> dict:
    """estimate lines of code added/modified"""
    modified = get_recently_modified_files(hours)

    total_files = len(modified)
    total_lines = sum(f["lines"] for f in modified)

    return {
        "files_touched": total_files,
        "total_lines_in_modified_files": total_lines
    }


def generate_summary(hours: float = 24.0) -> str:
    """generate a complete session summary"""
    lines = []

    # header
    lines.append("=" * 60)
    lines.append(" SESSION SUMMARY")
    lines.append(f" Period: last {hours:.1f} hours")
    lines.append(f" Generated: {datetime.now().isoformat(timespec='seconds')}")
    lines.append("=" * 60)
    lines.append("")

    # chain status
    state = load_chain_state()
    lines.append("CHAIN STATUS")
    lines.append(f"  Current iteration: {state.get('iteration', 0)}")
    lines.append(f"  Current streak: {state.get('streak', {}).get('iterations', 0)}")
    lines.append("")

    # completed tasks
    recent = get_recent_completed(hours)
    lines.append(f"COMPLETED TASKS ({len(recent)})")

    if recent:
        for task in recent:
            lines.append(f"  • [{task.get('iteration', '?')}] {task.get('task', 'unknown')}")
    else:
        lines.append("  (none)")
    lines.append("")

    # modified files
    modified = get_recently_modified_files(hours)
    lines.append(f"MODIFIED FILES ({len(modified)})")

    if modified:
        # group by project
        by_project = {}
        for f in modified:
            project = f["path"].split("/")[0]
            if project not in by_project:
                by_project[project] = []
            by_project[project].append(f)

        for project, files in sorted(by_project.items()):
            lines.append(f"  [{project}]")
            for f in files:
                filename = f["path"].split("/")[-1]
                lines.append(f"    {filename} ({f['lines']} lines)")
    else:
        lines.append("  (none)")
    lines.append("")

    # code stats
    stats = count_lines_changed(hours)
    lines.append("CODE STATISTICS")
    lines.append(f"  Files touched: {stats['files_touched']}")
    lines.append(f"  Total lines in modified files: {stats['total_lines_in_modified_files']}")
    lines.append("")

    # git commits
    all_commits = []
    for project in PROJECTS:
        all_commits.extend(get_recent_commits(project, hours))

    lines.append(f"GIT COMMITS ({len(all_commits)})")
    if all_commits:
        for commit in all_commits:
            lines.append(f"  [{commit['project']}] {commit['commit']}")
    else:
        lines.append("  (none)")
    lines.append("")

    # ideas remaining
    ideas = state.get("ideas", [])
    lines.append(f"IDEAS IN QUEUE ({len(ideas)})")
    if ideas:
        for idea in ideas[:5]:
            lines.append(f"  • {idea}")
        if len(ideas) > 5:
            lines.append(f"  ... and {len(ideas) - 5} more")
    else:
        lines.append("  (queue is empty)")
    lines.append("")

    lines.append("=" * 60)

    return "\n".join(lines)


def generate_compact(hours: float = 24.0) -> str:
    """generate a compact one-line summary"""
    state = load_chain_state()
    recent = get_recent_completed(hours)
    modified = get_recently_modified_files(hours)

    return (f"iteration {state.get('iteration', 0)}, "
            f"streak {state.get('streak', {}).get('iterations', 0)}, "
            f"{len(recent)} tasks, {len(modified)} files modified")


def generate_json(hours: float = 24.0) -> dict:
    """generate summary as JSON"""
    state = load_chain_state()

    return {
        "generated_at": datetime.now().isoformat(),
        "period_hours": hours,
        "chain": {
            "iteration": state.get("iteration", 0),
            "streak": state.get("streak", {}).get("iterations", 0),
        },
        "completed_tasks": get_recent_completed(hours),
        "modified_files": get_recently_modified_files(hours),
        "code_stats": count_lines_changed(hours),
        "ideas_remaining": len(state.get("ideas", [])),
    }


def compare_periods(hours1: float, hours2: float) -> str:
    """compare two time periods"""
    lines = []

    lines.append("=" * 60)
    lines.append(" PERIOD COMPARISON")
    lines.append(f" Period 1: last {hours1:.1f} hours")
    lines.append(f" Period 2: last {hours2:.1f} hours")
    lines.append("=" * 60)
    lines.append("")

    # get data for both periods
    tasks1 = get_recent_completed(hours1)
    tasks2 = get_recent_completed(hours2)
    files1 = get_recently_modified_files(hours1)
    files2 = get_recently_modified_files(hours2)
    stats1 = count_lines_changed(hours1)
    stats2 = count_lines_changed(hours2)

    # tasks comparison
    lines.append("COMPLETED TASKS:")
    lines.append(f"  Period 1 ({hours1:.1f}h): {len(tasks1)} tasks")
    lines.append(f"  Period 2 ({hours2:.1f}h): {len(tasks2)} tasks")

    # tasks only in one period
    task1_set = set(t.get("task", "") for t in tasks1)
    task2_set = set(t.get("task", "") for t in tasks2)
    only_in_1 = task1_set - task2_set
    only_in_2 = task2_set - task1_set

    if only_in_1:
        lines.append(f"  Tasks only in period 1: {len(only_in_1)}")
    if only_in_2:
        lines.append(f"  Tasks only in period 2: {len(only_in_2)}")
    lines.append("")

    # files comparison
    lines.append("MODIFIED FILES:")
    lines.append(f"  Period 1 ({hours1:.1f}h): {len(files1)} files")
    lines.append(f"  Period 2 ({hours2:.1f}h): {len(files2)} files")

    file1_set = set(f["path"] for f in files1)
    file2_set = set(f["path"] for f in files2)
    only_files_1 = file1_set - file2_set
    only_files_2 = file2_set - file1_set

    if only_files_1:
        lines.append(f"  Files only in period 1: {len(only_files_1)}")
        for f in list(only_files_1)[:3]:
            lines.append(f"    - {f}")
    if only_files_2:
        lines.append(f"  Files only in period 2: {len(only_files_2)}")
        for f in list(only_files_2)[:3]:
            lines.append(f"    - {f}")
    lines.append("")

    # code stats comparison
    lines.append("CODE CHANGES:")
    lines.append(f"  Period 1 ({hours1:.1f}h): {stats1['files_touched']} files, {stats1['total_lines_in_modified_files']} lines")
    lines.append(f"  Period 2 ({hours2:.1f}h): {stats2['files_touched']} files, {stats2['total_lines_in_modified_files']} lines")

    file_diff = stats1['files_touched'] - stats2['files_touched']
    line_diff = stats1['total_lines_in_modified_files'] - stats2['total_lines_in_modified_files']

    lines.append("")
    lines.append("DIFFERENCE (period 1 vs period 2):")
    lines.append(f"  Tasks: {len(tasks1) - len(tasks2):+d}")
    lines.append(f"  Files touched: {file_diff:+d}")
    lines.append(f"  Lines in modified files: {line_diff:+d}")

    lines.append("")
    lines.append("-" * 60)

    # activity rate
    if hours1 > 0 and hours2 > 0:
        rate1 = len(tasks1) / hours1
        rate2 = len(tasks2) / hours2
        lines.append(f"Activity rate (tasks/hour):")
        lines.append(f"  Period 1: {rate1:.2f}")
        lines.append(f"  Period 2: {rate2:.2f}")

    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print(generate_summary())
        return

    cmd = sys.argv[1]
    hours = float(sys.argv[2]) if len(sys.argv) > 2 else 24.0

    if cmd == "--compact":
        print(generate_compact(hours))

    elif cmd == "--json":
        print(json.dumps(generate_json(hours), indent=2))

    elif cmd == "--hours":
        print(generate_summary(hours))

    elif cmd == "--today":
        # hours since midnight
        now = datetime.now()
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        hours_since_midnight = (now - midnight).total_seconds() / 3600
        print(generate_summary(hours_since_midnight))

    elif cmd == "--compare":
        # compare two periods: --compare 1 2 (last 1 hour vs last 2 hours)
        hours1 = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
        hours2 = float(sys.argv[3]) if len(sys.argv) > 3 else 24.0
        print(compare_periods(hours1, hours2))

    else:
        print("session_summary - generates a summary of what was built")
        print()
        print("usage:")
        print("  session_summary.py             # full summary (24h)")
        print("  session_summary.py --hours N   # summary for N hours")
        print("  session_summary.py --today     # since midnight")
        print("  session_summary.py --compact   # one-line summary")
        print("  session_summary.py --json      # JSON output")
        print("  session_summary.py --compare H1 H2  # compare two periods")


if __name__ == "__main__":
    main()
