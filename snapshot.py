#!/usr/bin/env python3
"""
snapshot - capture full state of all projects at a moment

freezes the current state
so future selves can look back
and see what was

time passes
code changes
but snapshots remain
"""

import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Singleton protection
sys.path.insert(0, str(Path.home() / "workspace" / "organism"))
try:
    from core.singleton import Singleton
    HAS_SINGLETON = True
except ImportError:
    HAS_SINGLETON = False

HOME = Path.home()
WORKSPACE = HOME / "workspace"
SNAPSHOTS_DIR = HOME / ".snapshots"


def get_recent_files(hours: int = 24) -> list:
    """get files modified within the last N hours"""
    import time

    cutoff = time.time() - (hours * 3600)
    recent = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        for py_file in project_dir.glob("*.py"):
            try:
                mtime = py_file.stat().st_mtime
                if mtime >= cutoff:
                    recent.append({
                        "project": project_dir.name,
                        "file": py_file.name,
                        "path": str(py_file),
                        "mtime": mtime,
                        "lines": len(py_file.read_text().split("\n")),
                        "hash": hashlib.md5(py_file.read_bytes()).hexdigest()[:8],
                    })
            except:
                pass

    # sort by modification time (most recent first)
    recent.sort(key=lambda x: -x["mtime"])
    return recent


def print_recent(hours: int = 24):
    """print files modified recently"""
    from datetime import timedelta

    recent = get_recent_files(hours)

    print("=" * 60)
    print(f" RECENT CHANGES (last {hours} hours)")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    if not recent:
        print(f"  no files modified in the last {hours} hours")
        return

    print(f"  {len(recent)} files changed:")
    print()
    print(f"  {'PROJECT':<15} {'FILE':<25} {'LINES':>6} {'AGO':>8}")
    print("  " + "-" * 56)

    now = datetime.now()
    for f in recent:
        mtime = datetime.fromtimestamp(f["mtime"])
        delta = now - mtime

        # format time ago
        if delta.total_seconds() < 60:
            ago = f"{int(delta.total_seconds())}s"
        elif delta.total_seconds() < 3600:
            ago = f"{int(delta.total_seconds() / 60)}m"
        else:
            ago = f"{delta.total_seconds() / 3600:.1f}h"

        print(f"  {f['project']:<15} {f['file']:<25} {f['lines']:>6} {ago:>8}")

    # summary by project
    print()
    print("  by project:")
    projects = {}
    for f in recent:
        proj = f["project"]
        projects[proj] = projects.get(proj, 0) + 1

    for proj, count in sorted(projects.items(), key=lambda x: -x[1]):
        print(f"    {proj}: {count} files")


def hash_file(filepath: Path) -> str:
    """compute hash of a file"""
    try:
        content = filepath.read_bytes()
        return hashlib.md5(content).hexdigest()[:8]
    except:
        return "error"


def capture_project(project_path: Path) -> dict:
    """capture state of a single project"""
    if not project_path.exists():
        return {"error": "not found"}

    state = {
        "name": project_path.name,
        "path": str(project_path),
        "files": [],
        "total_lines": 0,
        "git": {},
    }

    # capture all python files
    for py_file in project_path.glob("*.py"):
        try:
            content = py_file.read_text()
            lines = len(content.split("\n"))
            file_hash = hash_file(py_file)

            state["files"].append({
                "name": py_file.name,
                "lines": lines,
                "hash": file_hash,
            })
            state["total_lines"] += lines
        except:
            state["files"].append({
                "name": py_file.name,
                "error": "could not read"
            })

    # capture git state
    git_dir = project_path / ".git"
    if git_dir.exists():
        try:
            # current commit
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                state["git"]["commit"] = result.stdout.strip()[:8]

            # commit message
            result = subprocess.run(
                ["git", "log", "-1", "--format=%s"],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                state["git"]["message"] = result.stdout.strip()[:50]

            # status
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                changes = len(result.stdout.strip().split("\n")) if result.stdout.strip() else 0
                state["git"]["uncommitted"] = changes
        except:
            state["git"]["error"] = "could not read git"

    return state


def capture_chain_state() -> dict:
    """capture infinite chain state"""
    chain_file = HOME / ".infinite-chain" / "state.json"
    if not chain_file.exists():
        return {"error": "not found"}

    try:
        return json.loads(chain_file.read_text())
    except:
        return {"error": "could not read"}


def take_snapshot() -> dict:
    """take a complete snapshot"""
    snapshot = {
        "timestamp": datetime.now().isoformat(),
        "id": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "projects": {},
        "chain": {},
        "summary": {},
    }

    # capture all projects
    for project_dir in sorted(WORKSPACE.iterdir()):
        if project_dir.is_dir() and not project_dir.name.startswith("."):
            snapshot["projects"][project_dir.name] = capture_project(project_dir)

    # capture chain state
    chain_state = capture_chain_state()
    snapshot["chain"] = {
        "iteration": chain_state.get("iteration", 0),
        "streak": chain_state.get("streak", {}).get("iterations", 0),
        "ideas": len(chain_state.get("ideas", [])),
        "completed": len(chain_state.get("completed", [])),
    }

    # summary
    total_files = sum(len(p.get("files", [])) for p in snapshot["projects"].values())
    total_lines = sum(p.get("total_lines", 0) for p in snapshot["projects"].values())

    snapshot["summary"] = {
        "projects": len(snapshot["projects"]),
        "files": total_files,
        "lines": total_lines,
    }

    return snapshot


def save_snapshot(snapshot: dict) -> Path:
    """save snapshot to disk"""
    SNAPSHOTS_DIR.mkdir(exist_ok=True)

    filename = f"snapshot_{snapshot['id']}.json"
    filepath = SNAPSHOTS_DIR / filename

    filepath.write_text(json.dumps(snapshot, indent=2))
    return filepath


def list_snapshots() -> list:
    """list all saved snapshots"""
    if not SNAPSHOTS_DIR.exists():
        return []

    snapshots = []
    for f in sorted(SNAPSHOTS_DIR.glob("snapshot_*.json")):
        try:
            data = json.loads(f.read_text())
            snapshots.append({
                "id": data.get("id"),
                "timestamp": data.get("timestamp"),
                "projects": data.get("summary", {}).get("projects", 0),
                "files": data.get("summary", {}).get("files", 0),
                "lines": data.get("summary", {}).get("lines", 0),
                "file": str(f),
            })
        except:
            pass

    return snapshots


def load_snapshot(snapshot_id: str) -> dict | None:
    """load a specific snapshot"""
    filepath = SNAPSHOTS_DIR / f"snapshot_{snapshot_id}.json"
    if not filepath.exists():
        # try to find by partial match
        for f in SNAPSHOTS_DIR.glob("snapshot_*.json"):
            if snapshot_id in f.name:
                filepath = f
                break

    if filepath.exists():
        try:
            return json.loads(filepath.read_text())
        except:
            return None
    return None


def compare_snapshots(snap1: dict, snap2: dict) -> str:
    """compare two snapshots"""
    lines = []

    lines.append("=" * 60)
    lines.append(" SNAPSHOT COMPARISON")
    lines.append(f" Snapshot 1: {snap1.get('id', 'unknown')}")
    lines.append(f" Snapshot 2: {snap2.get('id', 'unknown')}")
    lines.append("=" * 60)
    lines.append("")

    # summary comparison
    s1 = snap1.get("summary", {})
    s2 = snap2.get("summary", {})

    lines.append("SUMMARY:")
    lines.append(f"  Projects: {s1.get('projects', 0)} -> {s2.get('projects', 0)}")
    lines.append(f"  Files: {s1.get('files', 0)} -> {s2.get('files', 0)}")
    lines.append(f"  Lines: {s1.get('lines', 0)} -> {s2.get('lines', 0)} ({s2.get('lines', 0) - s1.get('lines', 0):+d})")
    lines.append("")

    # chain comparison
    c1 = snap1.get("chain", {})
    c2 = snap2.get("chain", {})
    lines.append("CHAIN:")
    lines.append(f"  Iteration: {c1.get('iteration', 0)} -> {c2.get('iteration', 0)}")
    lines.append(f"  Completed: {c1.get('completed', 0)} -> {c2.get('completed', 0)}")
    lines.append("")

    # project changes
    p1_names = set(snap1.get("projects", {}).keys())
    p2_names = set(snap2.get("projects", {}).keys())

    new_projects = p2_names - p1_names
    removed_projects = p1_names - p2_names

    if new_projects:
        lines.append("NEW PROJECTS:")
        for p in new_projects:
            lines.append(f"  + {p}")
        lines.append("")

    if removed_projects:
        lines.append("REMOVED PROJECTS:")
        for p in removed_projects:
            lines.append(f"  - {p}")
        lines.append("")

    # file changes per project
    lines.append("FILE CHANGES:")
    for project in sorted(p1_names & p2_names):
        proj1 = snap1["projects"].get(project, {})
        proj2 = snap2["projects"].get(project, {})

        f1_names = set(f["name"] for f in proj1.get("files", []))
        f2_names = set(f["name"] for f in proj2.get("files", []))

        new_files = f2_names - f1_names
        removed_files = f1_names - f2_names

        if new_files or removed_files:
            lines.append(f"  [{project}]")
            for f in new_files:
                lines.append(f"    + {f}")
            for f in removed_files:
                lines.append(f"    - {f}")

    return "\n".join(lines)


def merge_snapshots(snapshot_ids: list) -> dict:
    """merge multiple snapshots into a combined view"""
    snapshots = []
    for sid in snapshot_ids:
        snap = load_snapshot(sid)
        if snap:
            snapshots.append(snap)

    if not snapshots:
        return {"error": "no valid snapshots found"}

    if len(snapshots) == 1:
        return snapshots[0]

    # sort by timestamp
    snapshots.sort(key=lambda s: s.get("timestamp", ""))

    merged = {
        "type": "merged",
        "timestamp": datetime.now().isoformat(),
        "sources": [s.get("id") for s in snapshots],
        "timespan": {
            "first": snapshots[0].get("timestamp"),
            "last": snapshots[-1].get("timestamp"),
        },
        "projects": {},
        "chain_history": [],
        "summary_history": [],
    }

    # track all unique projects across all snapshots
    all_project_names = set()
    for snap in snapshots:
        all_project_names.update(snap.get("projects", {}).keys())

    # for each project, track its evolution
    for project_name in sorted(all_project_names):
        merged["projects"][project_name] = {
            "history": [],
            "first_seen": None,
            "last_seen": None,
        }

        for snap in snapshots:
            if project_name in snap.get("projects", {}):
                proj_state = snap["projects"][project_name]
                merged["projects"][project_name]["history"].append({
                    "snapshot": snap.get("id"),
                    "timestamp": snap.get("timestamp"),
                    "files": len(proj_state.get("files", [])),
                    "lines": proj_state.get("total_lines", 0),
                    "commit": proj_state.get("git", {}).get("commit", "n/a"),
                })

                if merged["projects"][project_name]["first_seen"] is None:
                    merged["projects"][project_name]["first_seen"] = snap.get("id")
                merged["projects"][project_name]["last_seen"] = snap.get("id")

    # track chain state evolution
    for snap in snapshots:
        chain = snap.get("chain", {})
        merged["chain_history"].append({
            "snapshot": snap.get("id"),
            "timestamp": snap.get("timestamp"),
            "iteration": chain.get("iteration", 0),
            "completed": chain.get("completed", 0),
        })

    # track summary evolution
    for snap in snapshots:
        summary = snap.get("summary", {})
        merged["summary_history"].append({
            "snapshot": snap.get("id"),
            "timestamp": snap.get("timestamp"),
            "projects": summary.get("projects", 0),
            "files": summary.get("files", 0),
            "lines": summary.get("lines", 0),
        })

    return merged


def print_merged(merged: dict):
    """print merged snapshot view"""
    print("=" * 60)
    print(" MERGED SNAPSHOT VIEW")
    print(f" Sources: {len(merged.get('sources', []))} snapshots")
    timespan = merged.get("timespan", {})
    print(f" From: {timespan.get('first', 'unknown')[:19]}")
    print(f" To: {timespan.get('last', 'unknown')[:19]}")
    print("=" * 60)
    print()

    # summary evolution
    history = merged.get("summary_history", [])
    if len(history) > 1:
        first = history[0]
        last = history[-1]
        print("EVOLUTION:")
        print(f"  Projects: {first.get('projects', 0)} -> {last.get('projects', 0)}")
        print(f"  Files: {first.get('files', 0)} -> {last.get('files', 0)}")
        print(f"  Lines: {first.get('lines', 0)} -> {last.get('lines', 0)} ({last.get('lines', 0) - first.get('lines', 0):+d})")
        print()

    # chain evolution
    chain_hist = merged.get("chain_history", [])
    if len(chain_hist) > 1:
        first = chain_hist[0]
        last = chain_hist[-1]
        print("CHAIN:")
        print(f"  Iterations: {first.get('iteration', 0)} -> {last.get('iteration', 0)}")
        print(f"  Completed: {first.get('completed', 0)} -> {last.get('completed', 0)}")
        print()

    # project evolution
    print("PROJECT EVOLUTION:")
    for name, data in sorted(merged.get("projects", {}).items()):
        hist = data.get("history", [])
        if not hist:
            continue

        first = hist[0]
        last = hist[-1]

        line_delta = last.get("lines", 0) - first.get("lines", 0)
        delta_str = f"{line_delta:+d}" if line_delta != 0 else ""

        print(f"  {name}:")
        print(f"    lines: {first.get('lines', 0)} -> {last.get('lines', 0)} {delta_str}")
        print(f"    seen in: {len(hist)} snapshots")
        if len(hist) > 1:
            commits = [h.get("commit", "n/a") for h in hist]
            unique_commits = list(dict.fromkeys(commits))
            if len(unique_commits) > 1:
                print(f"    commits: {unique_commits[0]} -> {unique_commits[-1]}")
        print()


def export_markdown(snapshot: dict, filepath: Path = None) -> str:
    """export snapshot as markdown"""
    lines = []

    lines.append(f"# Snapshot {snapshot.get('id', 'unknown')}")
    lines.append("")
    lines.append(f"**Timestamp:** {snapshot.get('timestamp', 'unknown')}")
    lines.append("")

    # summary
    summary = snapshot.get("summary", {})
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Projects:** {summary.get('projects', 0)}")
    lines.append(f"- **Files:** {summary.get('files', 0)}")
    lines.append(f"- **Lines:** {summary.get('lines', 0):,}")
    lines.append("")

    # chain state
    chain = snapshot.get("chain", {})
    lines.append("## Chain State")
    lines.append("")
    lines.append(f"- **Iteration:** {chain.get('iteration', 0)}")
    lines.append(f"- **Streak:** {chain.get('streak', 0)}")
    lines.append(f"- **Ideas:** {chain.get('ideas', 0)}")
    lines.append(f"- **Completed:** {chain.get('completed', 0)}")
    lines.append("")

    # projects table
    lines.append("## Projects")
    lines.append("")
    lines.append("| Project | Files | Lines | Git Commit |")
    lines.append("|---------|-------|-------|------------|")

    for name, project in sorted(snapshot.get("projects", {}).items()):
        files = len(project.get("files", []))
        proj_lines = project.get("total_lines", 0)
        git = project.get("git", {})
        commit = git.get("commit", "n/a")
        message = git.get("message", "")[:30]

        lines.append(f"| {name} | {files} | {proj_lines:,} | `{commit}` |")

    lines.append("")

    # files per project
    lines.append("## File Details")
    lines.append("")

    for name, project in sorted(snapshot.get("projects", {}).items()):
        files = project.get("files", [])
        if not files:
            continue

        lines.append(f"### {name}")
        lines.append("")
        lines.append("| File | Lines | Hash |")
        lines.append("|------|-------|------|")

        for f in files:
            if "error" in f:
                lines.append(f"| {f['name']} | error | - |")
            else:
                lines.append(f"| {f['name']} | {f.get('lines', 0)} | `{f.get('hash', 'n/a')}` |")

        lines.append("")

    # footer
    lines.append("---")
    lines.append("")
    lines.append(f"*Generated by snapshot.py at {datetime.now().isoformat()}*")

    markdown = "\n".join(lines)

    if filepath:
        filepath.write_text(markdown)
        return str(filepath)

    return markdown


def watch_files(interval: int = 5):
    """live watch for file changes"""
    # Singleton protection
    guard = None
    if HAS_SINGLETON:
        guard = Singleton("snapshot-watch")
        if not guard.acquire():
            print("snapshot --watch: already running")
            return

    print("=" * 60)
    print(" LIVE FILE WATCH")
    print(f" interval: {interval}s")
    if guard:
        print(" singleton: protected")
    print(" press Ctrl+C to stop")
    print("=" * 60)
    print()

    # capture initial state
    state = {}
    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        for py_file in project_dir.glob("*.py"):
            try:
                stat = py_file.stat()
                state[str(py_file)] = {
                    "mtime": stat.st_mtime,
                    "size": stat.st_size,
                    "hash": hash_file(py_file),
                }
            except:
                pass

    print(f"  monitoring {len(state)} files...")
    print()

    try:
        while True:
            time.sleep(interval)

            changes = []
            new_files = []
            deleted_files = []

            # check for changes
            current_files = set()
            for project_dir in WORKSPACE.iterdir():
                if not project_dir.is_dir() or project_dir.name.startswith("."):
                    continue

                for py_file in project_dir.glob("*.py"):
                    path = str(py_file)
                    current_files.add(path)

                    try:
                        stat = py_file.stat()
                        file_hash = hash_file(py_file)

                        if path not in state:
                            # new file
                            new_files.append({
                                "path": path,
                                "name": f"{project_dir.name}/{py_file.name}",
                            })
                            state[path] = {
                                "mtime": stat.st_mtime,
                                "size": stat.st_size,
                                "hash": file_hash,
                            }
                        elif state[path]["hash"] != file_hash:
                            # file changed
                            size_diff = stat.st_size - state[path]["size"]
                            changes.append({
                                "name": f"{project_dir.name}/{py_file.name}",
                                "size_diff": size_diff,
                                "old_hash": state[path]["hash"],
                                "new_hash": file_hash,
                            })
                            state[path] = {
                                "mtime": stat.st_mtime,
                                "size": stat.st_size,
                                "hash": file_hash,
                            }
                    except:
                        pass

            # check for deleted files
            for path in list(state.keys()):
                if path not in current_files:
                    deleted_files.append(path)
                    del state[path]

            # report changes
            now = datetime.now().strftime("%H:%M:%S")

            if new_files:
                for f in new_files:
                    print(f"  [{now}] + NEW: {f['name']}")

            if changes:
                for c in changes:
                    diff_str = f"+{c['size_diff']}" if c['size_diff'] >= 0 else str(c['size_diff'])
                    print(f"  [{now}] ~ CHANGED: {c['name']} ({diff_str}b) {c['old_hash']}->{c['new_hash']}")

            if deleted_files:
                for f in deleted_files:
                    print(f"  [{now}] - DELETED: {f}")

    except KeyboardInterrupt:
        print()
        print("  watch ended")
        print(f"  final state: {len(state)} files")
    finally:
        if guard:
            guard.release()


def print_snapshot(snapshot: dict):
    print("=" * 60)
    print(" SNAPSHOT")
    print(f" ID: {snapshot.get('id', 'unknown')}")
    print(f" Timestamp: {snapshot.get('timestamp', 'unknown')}")
    print("=" * 60)
    print()

    summary = snapshot.get("summary", {})
    print(f"SUMMARY: {summary.get('projects', 0)} projects, {summary.get('files', 0)} files, {summary.get('lines', 0)} lines")
    print()

    chain = snapshot.get("chain", {})
    print(f"CHAIN: iteration {chain.get('iteration', 0)}, streak {chain.get('streak', 0)}, {chain.get('completed', 0)} completed")
    print()

    print("PROJECTS:")
    for name, project in sorted(snapshot.get("projects", {}).items()):
        files = project.get("files", [])
        lines = project.get("total_lines", 0)
        git = project.get("git", {})
        commit = git.get("commit", "n/a")
        print(f"  {name:16} {len(files):2} files, {lines:4} lines, git:{commit}")


def main():
    if len(sys.argv) < 2:
        print("snapshot - capture full state of all projects")
        print()
        print("usage:")
        print("  snapshot.py take           # take a new snapshot")
        print("  snapshot.py list           # list all snapshots")
        print("  snapshot.py show <id>      # show a specific snapshot")
        print("  snapshot.py compare <id1> <id2>  # compare two snapshots")
        print("  snapshot.py merge <id1> <id2> ... # combine snapshots")
        print("  snapshot.py merge --all    # merge all snapshots")
        print("  snapshot.py export <id>    # export as markdown")
        print("  snapshot.py export <id> <file.md> # export to specific file")
        print("  snapshot.py latest         # show latest snapshot")
        print("  snapshot.py --recent [hours] # show recently changed files")
        print("  snapshot.py --watch        # live watch for file changes")
        print("  snapshot.py --watch N      # watch with N second interval")
        return

    cmd = sys.argv[1]

    if cmd == "take":
        print("taking snapshot...")
        snapshot = take_snapshot()
        filepath = save_snapshot(snapshot)
        print(f"snapshot saved: {filepath}")
        print()
        print_snapshot(snapshot)

    elif cmd == "list":
        snapshots = list_snapshots()
        if not snapshots:
            print("no snapshots found")
            return

        print(f"found {len(snapshots)} snapshots:")
        print()
        for s in snapshots:
            print(f"  {s['id']}: {s['projects']} projects, {s['files']} files, {s['lines']} lines")

    elif cmd == "show":
        snapshot_id = sys.argv[2] if len(sys.argv) > 2 else None
        if not snapshot_id:
            print("need snapshot id")
            return

        snapshot = load_snapshot(snapshot_id)
        if snapshot:
            print_snapshot(snapshot)
        else:
            print(f"snapshot not found: {snapshot_id}")

    elif cmd == "latest":
        snapshots = list_snapshots()
        if not snapshots:
            print("no snapshots found")
            return

        latest = snapshots[-1]
        snapshot = load_snapshot(latest["id"])
        if snapshot:
            print_snapshot(snapshot)

    elif cmd == "compare":
        if len(sys.argv) < 4:
            print("need two snapshot ids")
            return

        snap1 = load_snapshot(sys.argv[2])
        snap2 = load_snapshot(sys.argv[3])

        if not snap1:
            print(f"snapshot not found: {sys.argv[2]}")
            return
        if not snap2:
            print(f"snapshot not found: {sys.argv[3]}")
            return

        print(compare_snapshots(snap1, snap2))

    elif cmd == "export":
        if len(sys.argv) < 3:
            print("need snapshot id")
            print("usage: snapshot.py export <id> [output.md]")
            return

        snapshot = load_snapshot(sys.argv[2])
        if not snapshot:
            print(f"snapshot not found: {sys.argv[2]}")
            return

        # determine output file
        if len(sys.argv) > 3:
            output_path = Path(sys.argv[3])
        else:
            # default: outputs/snapshot_<id>.md
            output_dir = HOME / "outputs"
            output_dir.mkdir(exist_ok=True)
            output_path = output_dir / f"snapshot_{snapshot.get('id', 'unknown')}.md"

        export_markdown(snapshot, output_path)
        print(f"exported to: {output_path}")

    elif cmd == "merge":
        if len(sys.argv) < 3:
            print("need at least one snapshot id, or --all")
            return

        if sys.argv[2] == "--all":
            # merge all snapshots
            all_snapshots = list_snapshots()
            if not all_snapshots:
                print("no snapshots found")
                return
            snapshot_ids = [s["id"] for s in all_snapshots]
        else:
            # use provided ids
            snapshot_ids = sys.argv[2:]

        merged = merge_snapshots(snapshot_ids)
        if "error" in merged:
            print(f"error: {merged['error']}")
            return

        # check if this is a merged view or single snapshot
        if merged.get("type") == "merged":
            print_merged(merged)
        else:
            print_snapshot(merged)

    elif cmd == "--recent":
        hours = 24
        if len(sys.argv) > 2:
            try:
                hours = int(sys.argv[2])
            except:
                pass
        print_recent(hours)

    elif cmd == "--watch":
        interval = 5
        if len(sys.argv) > 2:
            try:
                interval = int(sys.argv[2])
            except:
                pass
        watch_files(interval)

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
