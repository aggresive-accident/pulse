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
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
SNAPSHOTS_DIR = HOME / ".snapshots"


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


def print_snapshot(snapshot: dict):
    """print snapshot summary"""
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
        print("  snapshot.py latest         # show latest snapshot")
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

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
