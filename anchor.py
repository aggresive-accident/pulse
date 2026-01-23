#!/usr/bin/env python3
"""
anchor - mark key points in git history

milestones in the journey
places to return to
markers in the stream
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
ANCHORS_FILE = HOME / ".anchors.json"
CHAIN_STATE = HOME / ".infinite-chain" / "state.json"

# milestone intervals - auto-anchor at these iterations
MILESTONES = [25, 50, 75, 100, 125, 150, 175, 200, 250, 300, 400, 500, 1000]


def run_git(project_path: Path, args: list) -> tuple:
    """run git command and return (success, output)"""
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0, result.stdout.strip()
    except:
        return False, ""


def load_anchors() -> dict:
    """load saved anchors"""
    if ANCHORS_FILE.exists():
        try:
            return json.loads(ANCHORS_FILE.read_text())
        except:
            pass
    return {"anchors": []}


def get_chain_iteration() -> int:
    """get current chain iteration"""
    if CHAIN_STATE.exists():
        try:
            state = json.loads(CHAIN_STATE.read_text())
            return state.get("iteration", 0)
        except:
            pass
    return 0


def is_milestone(iteration: int) -> bool:
    """check if iteration is a milestone"""
    return iteration in MILESTONES


def get_next_milestone(iteration: int) -> int:
    """get the next milestone after current iteration"""
    for m in MILESTONES:
        if m > iteration:
            return m
    # beyond defined milestones, use every 100
    return ((iteration // 100) + 1) * 100


def has_milestone_anchor(iteration: int) -> bool:
    """check if we already have an anchor for this milestone"""
    data = load_anchors()
    anchor_name = f"iteration-{iteration}"
    for anchor in data.get("anchors", []):
        if anchor.get("name") == anchor_name:
            return True
    return False


def save_anchors(data: dict):
    """save anchors to file"""
    ANCHORS_FILE.write_text(json.dumps(data, indent=2))


def get_current_state() -> dict:
    """get current commit state of all projects"""
    state = {}

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue
        if not (project_dir / ".git").exists():
            continue

        success, commit = run_git(project_dir, ["rev-parse", "HEAD"])
        if success:
            _, message = run_git(project_dir, ["log", "-1", "--format=%s"])
            state[project_dir.name] = {
                "commit": commit[:8],
                "full_commit": commit,
                "message": message[:50],
            }

    return state


def drop_anchor(name: str, description: str = ""):
    """create a new anchor at current state"""
    data = load_anchors()

    state = get_current_state()

    anchor = {
        "name": name,
        "description": description,
        "timestamp": datetime.now().isoformat(),
        "state": state,
    }

    data["anchors"].append(anchor)
    save_anchors(data)

    print(f"anchor dropped: {name}")
    print(f"  time: {anchor['timestamp'][:19]}")
    print(f"  projects captured: {len(state)}")

    for proj, info in state.items():
        print(f"    {proj}: {info['commit']} - {info['message'][:30]}")


def list_anchors():
    """list all saved anchors"""
    data = load_anchors()
    anchors = data.get("anchors", [])

    if not anchors:
        print("no anchors saved")
        return

    print(f"anchors ({len(anchors)}):")
    print()

    for i, anchor in enumerate(anchors):
        name = anchor.get("name", "unnamed")
        ts = anchor.get("timestamp", "")[:19]
        desc = anchor.get("description", "")
        projects = len(anchor.get("state", {}))

        print(f"  [{i+1}] {name}")
        print(f"      {ts} - {projects} projects")
        if desc:
            print(f"      \"{desc}\"")
        print()


def show_anchor(name_or_idx: str):
    """show details of a specific anchor"""
    data = load_anchors()
    anchors = data.get("anchors", [])

    anchor = None

    # try as index
    try:
        idx = int(name_or_idx) - 1
        if 0 <= idx < len(anchors):
            anchor = anchors[idx]
    except:
        pass

    # try as name
    if not anchor:
        for a in anchors:
            if a.get("name") == name_or_idx:
                anchor = a
                break

    if not anchor:
        print(f"anchor not found: {name_or_idx}")
        return

    print(f"anchor: {anchor.get('name')}")
    print(f"  time: {anchor.get('timestamp', '')[:19]}")
    if anchor.get("description"):
        print(f"  description: {anchor['description']}")
    print()

    print("  state:")
    for proj, info in anchor.get("state", {}).items():
        print(f"    {proj}: {info['commit']} - {info['message']}")


def check_milestone(auto_anchor: bool = False) -> bool:
    """check if we're at a milestone and optionally auto-anchor"""
    iteration = get_chain_iteration()

    if iteration == 0:
        print("chain iteration unknown")
        return False

    print(f"current iteration: {iteration}")
    print(f"next milestone: {get_next_milestone(iteration)}")

    if is_milestone(iteration):
        if has_milestone_anchor(iteration):
            print(f"milestone {iteration} already anchored")
            return False
        else:
            print(f"MILESTONE {iteration} reached!")
            if auto_anchor:
                drop_anchor(
                    f"iteration-{iteration}",
                    f"Automatic milestone anchor at iteration {iteration}"
                )
                return True
            else:
                print("  run 'anchor.py milestone --auto' to anchor")
                return False
    else:
        print(f"not at a milestone ({MILESTONES[:5]}...)")
        return False


def compare_to_anchor(name_or_idx: str):
    data = load_anchors()
    anchors = data.get("anchors", [])

    anchor = None

    try:
        idx = int(name_or_idx) - 1
        if 0 <= idx < len(anchors):
            anchor = anchors[idx]
    except:
        pass

    if not anchor:
        for a in anchors:
            if a.get("name") == name_or_idx:
                anchor = a
                break

    if not anchor:
        print(f"anchor not found: {name_or_idx}")
        return

    current = get_current_state()
    saved = anchor.get("state", {})

    print(f"comparing to anchor: {anchor.get('name')}")
    print(f"  anchor time: {anchor.get('timestamp', '')[:19]}")
    print()

    changes = []
    for proj in set(current.keys()) | set(saved.keys()):
        if proj not in saved:
            changes.append((proj, "new", None, current[proj]))
        elif proj not in current:
            changes.append((proj, "removed", saved[proj], None))
        elif current[proj]["commit"] != saved[proj]["commit"]:
            changes.append((proj, "changed", saved[proj], current[proj]))

    if changes:
        print("  changes since anchor:")
        for proj, change_type, old, new in changes:
            if change_type == "changed":
                print(f"    {proj}: {old['commit']} -> {new['commit']}")

                # count commits between
                project_path = WORKSPACE / proj
                if project_path.exists():
                    success, count = run_git(project_path, [
                        "rev-list", "--count",
                        f"{old['full_commit']}..{new['full_commit']}"
                    ])
                    if success and count:
                        print(f"      ({count} commits since anchor)")
            elif change_type == "new":
                print(f"    {proj}: (new project)")
            elif change_type == "removed":
                print(f"    {proj}: (removed)")
    else:
        print("  no changes since anchor")


def main():
    if len(sys.argv) < 2:
        list_anchors()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("anchor - mark key points in git history")
        print()
        print("usage:")
        print("  anchor.py                  # list anchors")
        print("  anchor.py drop <name>      # create anchor")
        print("  anchor.py show <name>      # show anchor details")
        print("  anchor.py compare <name>   # compare current to anchor")
        print("  anchor.py milestone        # check if at chain milestone")
        print("  anchor.py milestone --auto # auto-anchor if at milestone")
        print("  anchor.py --json           # JSON output")
        print()
        print(f"milestones: {MILESTONES}")
        return

    elif cmd == "drop":
        if len(sys.argv) < 3:
            print("usage: anchor.py drop <name> [description]")
            return
        name = sys.argv[2]
        desc = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else ""
        drop_anchor(name, desc)

    elif cmd == "show":
        if len(sys.argv) < 3:
            print("usage: anchor.py show <name_or_index>")
            return
        show_anchor(sys.argv[2])

    elif cmd == "compare":
        if len(sys.argv) < 3:
            print("usage: anchor.py compare <name_or_index>")
            return
        compare_to_anchor(sys.argv[2])

    elif cmd == "--json":
        data = load_anchors()
        print(json.dumps(data, indent=2))

    elif cmd == "milestone":
        auto = "--auto" in sys.argv
        check_milestone(auto_anchor=auto)

    else:
        # maybe it's a name to show
        show_anchor(cmd)


if __name__ == "__main__":
    main()
