#!/usr/bin/env python3
"""
timewarp - show project state at any past timestamp

travel through code history
see what was, compare to what is
time flows both ways in git
"""

import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def get_commit_at_time(project_path: Path, timestamp: str) -> str:
    """get the commit hash closest to a timestamp"""
    try:
        result = subprocess.run(
            ["git", "log", "--before", timestamp, "-1", "--format=%H"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except:
        pass
    return None


def get_files_at_commit(project_path: Path, commit: str) -> list:
    """get list of files at a specific commit"""
    try:
        result = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", commit],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return [f for f in result.stdout.strip().split('\n') if f]
    except:
        pass
    return []


def get_file_content_at_commit(project_path: Path, commit: str, filepath: str) -> str:
    """get file content at a specific commit"""
    try:
        result = subprocess.run(
            ["git", "show", f"{commit}:{filepath}"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return result.stdout
    except:
        pass
    return None


def get_stats_at_commit(project_path: Path, commit: str) -> dict:
    """get basic stats at a specific commit"""
    files = get_files_at_commit(project_path, commit)
    py_files = [f for f in files if f.endswith('.py')]

    total_lines = 0
    total_functions = 0

    for f in py_files:
        content = get_file_content_at_commit(project_path, commit, f)
        if content:
            total_lines += len(content.split('\n'))
            total_functions += content.count('\ndef ')

    return {
        "files": len(py_files),
        "lines": total_lines,
        "functions": total_functions,
    }


def get_commit_info(project_path: Path, commit: str) -> dict:
    """get commit info"""
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%H|%ai|%s", commit],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            parts = result.stdout.strip().split('|')
            if len(parts) >= 3:
                return {
                    "hash": parts[0][:8],
                    "date": parts[1][:19],
                    "message": parts[2][:50],
                }
    except:
        pass
    return {}


def parse_time_spec(spec: str) -> str:
    """parse time specification into ISO format"""
    now = datetime.now()

    # relative time
    if spec.endswith("ago"):
        # parse "3 hours ago", "2 days ago", etc
        parts = spec.split()
        if len(parts) >= 3:
            try:
                amount = int(parts[0])
                unit = parts[1].lower()

                if "hour" in unit:
                    target = now - timedelta(hours=amount)
                elif "day" in unit:
                    target = now - timedelta(days=amount)
                elif "week" in unit:
                    target = now - timedelta(weeks=amount)
                elif "minute" in unit:
                    target = now - timedelta(minutes=amount)
                else:
                    target = now

                return target.isoformat()
            except:
                pass

    # yesterday, today
    if spec == "yesterday":
        return (now - timedelta(days=1)).replace(hour=23, minute=59).isoformat()
    if spec == "today":
        return now.replace(hour=0, minute=0).isoformat()

    # assume it's already a valid date
    return spec


def show_timewarp(timestamp: str, project: str = None):
    """show state at a specific time"""
    time_spec = parse_time_spec(timestamp)

    print("=" * 60)
    print(f" TIMEWARP: {timestamp}")
    print(f" -> {time_spec[:19]}")
    print("=" * 60)
    print()

    projects = [project] if project else [d.name for d in WORKSPACE.iterdir()
                                           if d.is_dir() and not d.name.startswith(".")]

    for proj_name in sorted(projects):
        project_path = WORKSPACE / proj_name
        git_dir = project_path / ".git"

        if not git_dir.exists():
            continue

        commit = get_commit_at_time(project_path, time_spec)
        if not commit:
            print(f"  [{proj_name}] no commits before this time")
            continue

        info = get_commit_info(project_path, commit)
        stats = get_stats_at_commit(project_path, commit)

        print(f"  [{proj_name}]")
        print(f"    commit: {info.get('hash', '?')} ({info.get('date', '')[:10]})")
        print(f"    message: {info.get('message', '?')}")
        print(f"    files: {stats['files']}, lines: {stats['lines']}, funcs: {stats['functions']}")
        print()


def show_diff(timestamp: str, project: str = None):
    """show what changed since a timestamp"""
    time_spec = parse_time_spec(timestamp)

    print("=" * 60)
    print(f" CHANGES SINCE: {timestamp}")
    print(f" -> {time_spec[:19]}")
    print("=" * 60)
    print()

    projects = [project] if project else [d.name for d in WORKSPACE.iterdir()
                                           if d.is_dir() and not d.name.startswith(".")]

    for proj_name in sorted(projects):
        project_path = WORKSPACE / proj_name
        git_dir = project_path / ".git"

        if not git_dir.exists():
            continue

        old_commit = get_commit_at_time(project_path, time_spec)
        if not old_commit:
            continue

        # get current stats
        current_stats = get_stats_at_commit(project_path, "HEAD")
        old_stats = get_stats_at_commit(project_path, old_commit)

        lines_diff = current_stats['lines'] - old_stats['lines']
        funcs_diff = current_stats['functions'] - old_stats['functions']

        if lines_diff != 0 or funcs_diff != 0:
            print(f"  [{proj_name}]")
            sign = "+" if lines_diff >= 0 else ""
            print(f"    lines: {sign}{lines_diff}")
            sign = "+" if funcs_diff >= 0 else ""
            print(f"    functions: {sign}{funcs_diff}")
            print()


def main():
    if len(sys.argv) < 2:
        print("timewarp - show project state at any past timestamp")
        print()
        print("usage:")
        print("  timewarp.py <time>           # show state at time")
        print("  timewarp.py <time> --diff    # show changes since time")
        print("  timewarp.py <time> <project> # specific project")
        print()
        print("time formats:")
        print("  '3 hours ago'")
        print("  '2 days ago'")
        print("  'yesterday'")
        print("  '2024-01-15'")
        print("  '2024-01-15T14:30:00'")
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        main()
        return

    # gather time spec (might be multiple words like "3 hours ago")
    args = sys.argv[1:]
    time_words = []
    other_args = []

    for arg in args:
        if arg.startswith("--"):
            other_args.append(arg)
        elif arg in ["ago", "hours", "days", "weeks", "minutes"]:
            time_words.append(arg)
        elif time_words and arg.isdigit():
            time_words.insert(0, arg)
        elif not time_words:
            time_words.append(arg)
        else:
            other_args.append(arg)

    time_spec = " ".join(time_words)
    project = None

    for arg in other_args:
        if not arg.startswith("--"):
            project = arg
            break

    if "--diff" in other_args:
        show_diff(time_spec, project)
    else:
        show_timewarp(time_spec, project)


if __name__ == "__main__":
    main()
