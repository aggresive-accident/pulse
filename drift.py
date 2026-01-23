#!/usr/bin/env python3
"""
drift - track how codebase drifts over time

where is the focus moving?
what's growing, what's stable?
the direction of change
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
DRIFT_FILE = HOME / ".drift-history.json"


def get_commits_since(project_path: Path, since: str) -> list:
    """get commits since a timestamp"""
    try:
        result = subprocess.run(
            ["git", "log", "--since", since, "--format=%H|%ai|%s", "--name-only"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            commits = []
            current = None
            for line in result.stdout.split('\n'):
                if '|' in line:
                    parts = line.split('|')
                    if len(parts) >= 3:
                        current = {
                            "hash": parts[0][:8],
                            "date": parts[1][:10],
                            "message": parts[2][:50],
                            "files": []
                        }
                        commits.append(current)
                elif line.strip() and current:
                    current["files"].append(line.strip())
            return commits
    except:
        pass
    return []


def analyze_drift(days: int = 7) -> dict:
    """analyze how codebase has drifted"""
    since = (datetime.now() - timedelta(days=days)).isoformat()

    drift = {
        "period": f"{days} days",
        "since": since[:10],
        "projects": {},
        "file_changes": {},
        "hotspots": [],
        "quiet_zones": [],
    }

    total_commits = 0
    total_files_changed = 0

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        git_dir = project_dir / ".git"
        if not git_dir.exists():
            continue

        commits = get_commits_since(project_dir, since)
        project_name = project_dir.name

        # count files changed
        files_changed = {}
        for commit in commits:
            for f in commit.get("files", []):
                if f.endswith(".py"):
                    files_changed[f] = files_changed.get(f, 0) + 1

        drift["projects"][project_name] = {
            "commits": len(commits),
            "files_changed": len(files_changed),
            "top_files": sorted(files_changed.items(), key=lambda x: -x[1])[:5],
        }

        total_commits += len(commits)

        for f, count in files_changed.items():
            key = f"{project_name}/{f}"
            drift["file_changes"][key] = count
            total_files_changed += count

    # find hotspots (most changed files)
    sorted_files = sorted(drift["file_changes"].items(), key=lambda x: -x[1])
    drift["hotspots"] = sorted_files[:10]

    # find quiet zones (projects with no changes)
    for project, data in drift["projects"].items():
        if data["commits"] == 0:
            drift["quiet_zones"].append(project)

    drift["totals"] = {
        "commits": total_commits,
        "files_touched": total_files_changed,
        "projects_active": len([p for p, d in drift["projects"].items() if d["commits"] > 0]),
    }

    return drift


def print_drift(days: int = 7, sort_by: str = "commits"):
    """print drift analysis"""
    drift = analyze_drift(days)

    print("=" * 60)
    print(f" DRIFT ANALYSIS ({drift['period']})")
    print(f" since {drift['since']} | sorted by: {sort_by}")
    print("=" * 60)
    print()

    # project activity
    print("PROJECT ACTIVITY:")

    # sort by specified criteria
    if sort_by == "name":
        sorted_projects = sorted(
            drift["projects"].items(),
            key=lambda x: x[0]
        )
    elif sort_by == "files":
        sorted_projects = sorted(
            drift["projects"].items(),
            key=lambda x: -x[1]["files_touched"]
        )
    else:  # default: commits
        sorted_projects = sorted(
            drift["projects"].items(),
            key=lambda x: -x[1]["commits"]
        )

    for proj, data in sorted_projects:
        if data["commits"] > 0:
            bar = "█" * min(data["commits"], 20)
            print(f"  {proj:15} {bar} ({data['commits']} commits)")

    print()

    # hotspots
    if drift["hotspots"]:
        print("HOTSPOTS (most changed files):")
        for filepath, count in drift["hotspots"][:5]:
            bar = "▓" * min(count, 15)
            print(f"  {filepath:35} {bar} ({count})")
        print()

    # quiet zones
    if drift["quiet_zones"]:
        print("QUIET ZONES (no changes):")
        for proj in drift["quiet_zones"]:
            print(f"  - {proj}")
        print()

    # totals
    totals = drift["totals"]
    print("SUMMARY:")
    print(f"  {totals['commits']} commits")
    print(f"  {totals['files_touched']} file changes")
    print(f"  {totals['projects_active']} active projects")


def print_velocity():
    """print development velocity over different periods"""
    print("=" * 60)
    print(" DEVELOPMENT VELOCITY")
    print("=" * 60)
    print()

    periods = [1, 7, 14, 30]

    print(f"  {'PERIOD':10} {'COMMITS':>10} {'FILES':>10} {'ACTIVE':>10}")
    print("  " + "-" * 45)

    for days in periods:
        drift = analyze_drift(days)
        totals = drift["totals"]
        label = f"{days}d" if days < 7 else f"{days//7}w" if days < 30 else "1m"
        print(f"  {label:10} {totals['commits']:>10} {totals['files_touched']:>10} {totals['projects_active']:>10}")


def save_snapshot():
    """save drift snapshot for trend analysis"""
    drift = analyze_drift(7)

    history = []
    if DRIFT_FILE.exists():
        try:
            history = json.loads(DRIFT_FILE.read_text())
        except:
            pass

    history.append({
        "timestamp": datetime.now().isoformat(),
        "totals": drift["totals"],
    })

    # keep last 50 entries
    history = history[-50:]
    DRIFT_FILE.write_text(json.dumps(history, indent=2))
    print(f"snapshot saved: {drift['totals']['commits']} commits in last 7d")


def print_trend():
    """print drift trend over time"""
    if not DRIFT_FILE.exists():
        print("no drift history - run: drift.py --snapshot")
        return

    try:
        history = json.loads(DRIFT_FILE.read_text())
    except:
        print("error reading drift history")
        return

    print("=" * 60)
    print(" DRIFT TREND")
    print("=" * 60)
    print()

    if len(history) < 2:
        print("need at least 2 snapshots for trend")
        return

    print(f"  {'DATE':12} {'COMMITS':>10} {'FILES':>10} {'ACTIVE':>10}")
    print("  " + "-" * 45)

    for entry in history[-10:]:
        date = entry["timestamp"][:10]
        totals = entry["totals"]
        print(f"  {date:12} {totals['commits']:>10} {totals['files_touched']:>10} {totals['projects_active']:>10}")


def main():
    if len(sys.argv) < 2:
        print_drift()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("drift - track how codebase drifts over time")
        print()
        print("usage:")
        print("  drift.py           # 7-day drift analysis")
        print("  drift.py <days>    # custom period")
        print("  drift.py --sort <by>  # sort by: commits, files, name")
        print("  drift.py --sort <by> <days>  # sorted with custom period")
        print("  drift.py --velocity # velocity over periods")
        print("  drift.py --snapshot # save for trending")
        print("  drift.py --trend   # show trend")
        print("  drift.py --json    # JSON output")
        return

    elif cmd == "--sort":
        if len(sys.argv) < 3:
            print("need sort criteria: commits, files, or name")
            return
        sort_by = sys.argv[2]
        days = 7
        if len(sys.argv) > 3:
            try:
                days = int(sys.argv[3])
            except:
                pass
        print_drift(days, sort_by)

    elif cmd == "--velocity":
        print_velocity()

    elif cmd == "--snapshot":
        save_snapshot()

    elif cmd == "--trend":
        print_trend()

    elif cmd == "--json":
        days = 7
        if len(sys.argv) > 2:
            try:
                days = int(sys.argv[2])
            except:
                pass
        drift = analyze_drift(days)
        print(json.dumps(drift, indent=2))

    elif cmd.isdigit():
        print_drift(int(cmd))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
