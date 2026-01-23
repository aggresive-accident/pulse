#!/usr/bin/env python3
"""
pulse - check the heartbeat of this environment
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
HISTORY_FILE = HOME / ".pulse-history.json"
WORKSPACE = HOME / "workspace"


def run_command(cmd: list[str], cwd: Path | None = None) -> tuple[int, str]:
    """Run a command and return exit code and output."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return 1, "(timed out)"
    except Exception as e:
        return 1, f"(error: {e})"


def section(title: str) -> None:
    """Print a section header."""
    print(f"\n{'=' * 40}")
    print(f" {title}")
    print('=' * 40)


def check_git_status(project_path: Path) -> dict:
    """Check git status for a project."""
    if not (project_path / ".git").exists():
        return {"status": "not a git repo"}

    code, output = run_command(["git", "status", "--porcelain"], cwd=project_path)
    if code != 0:
        return {"status": "error", "output": output}

    if output.strip():
        return {"status": "dirty", "changes": len(output.strip().split("\n"))}
    return {"status": "clean"}


def run_project(name: str, cmd: list[str], cwd: Path) -> str:
    """Run a project and return its output."""
    code, output = run_command(cmd, cwd=cwd)
    return output.strip() if output.strip() else "(no output)"


def pulse_projects() -> None:
    """Show output from each project."""
    section("PROJECT OUTPUTS")

    projects = [
        ("murmur", ["python3", "murmur.py", "2"]),
        ("selfsame", ["python3", "selfsame.py"]),
        ("witness", ["python3", "witness.py", str(WORKSPACE)]),
        ("relay", ["python3", "relay.py", "--last", "2"]),
    ]

    for name, cmd in projects:
        project_path = WORKSPACE / name
        if not project_path.exists():
            continue

        print(f"\n--- {name} ---")
        output = run_project(name, cmd, project_path)
        # Truncate long output
        lines = output.split("\n")
        if len(lines) > 8:
            print("\n".join(lines[:8]))
            print(f"  ... ({len(lines) - 8} more lines)")
        else:
            print(output)


def pulse_git() -> None:
    """Show git status across all projects."""
    section("GIT STATUS")

    for project_path in sorted(WORKSPACE.iterdir()):
        if not project_path.is_dir():
            continue
        if project_path.name.startswith("."):
            continue

        status = check_git_status(project_path)

        if status["status"] == "clean":
            print(f"  {project_path.name}: ✓ clean")
        elif status["status"] == "dirty":
            print(f"  {project_path.name}: ✗ {status['changes']} uncommitted changes")
        elif status["status"] == "not a git repo":
            print(f"  {project_path.name}: - not a repo")
        else:
            print(f"  {project_path.name}: ? {status.get('output', 'unknown')}")


def pulse_environment() -> None:
    """Show environment info."""
    section("ENVIRONMENT")

    # Count files in key directories
    dirs = ["workspace", "notes", "scratch", "outputs", "uploads"]
    for d in dirs:
        path = HOME / d
        if path.exists():
            files = list(path.rglob("*"))
            file_count = len([f for f in files if f.is_file()])
            print(f"  ~/{d}: {file_count} files")
        else:
            print(f"  ~/{d}: (missing)")

    # Relay chain length
    chain_file = HOME / ".relay-chain.json"
    if chain_file.exists():
        import json
        try:
            chain = json.loads(chain_file.read_text())
            print(f"  relay chain: {len(chain)} entries")
        except:
            print(f"  relay chain: (unreadable)")


def pulse_chain() -> None:
    """Show infinite chain status."""
    section("INFINITE CHAIN")

    import json
    state_file = HOME / ".infinite-chain" / "state.json"
    operator_file = HOME / ".infinite-chain" / ".operator"

    if not state_file.exists():
        print("  (not initialized)")
        return

    try:
        state = json.loads(state_file.read_text())
    except:
        print("  (state unreadable)")
        return

    print(f"  iteration: {state.get('iteration', 0)}")
    print(f"  streak: {state.get('streak', {}).get('iterations', 0)} iterations")
    print(f"  ideas queued: {len(state.get('ideas', []))}")
    print(f"  tasks completed: {len(state.get('completed', []))}")

    if state.get('current_focus'):
        print(f"  focus: {state['current_focus']}")

    # Check operator mode
    if operator_file.exists():
        lines = operator_file.read_text().strip().split('\n')
        active_commands = [l.strip() for l in lines if l.strip() and not l.strip().startswith('#')]
        if any(l == "STOP" for l in active_commands):
            print("  operator: STOPPED")
        elif any(l.startswith("PRIORITY:") for l in active_commands):
            print("  operator: has priority")
        elif active_commands:
            print("  operator: directed")
        else:
            print("  operator: autonomous")


def pulse_commits() -> None:
    """Show last commit times per project."""
    section("RECENT COMMITS")

    for project_path in sorted(WORKSPACE.iterdir()):
        if not project_path.is_dir():
            continue
        if project_path.name.startswith("."):
            continue
        if not (project_path / ".git").exists():
            continue

        code, output = run_command(
            ["git", "log", "-1", "--format=%cr - %s"],
            cwd=project_path
        )
        if code == 0 and output.strip():
            msg = output.strip()
            if len(msg) > 50:
                msg = msg[:47] + "..."
            print(f"  {project_path.name}: {msg}")
        else:
            print(f"  {project_path.name}: (no commits)")


def load_history() -> list[dict]:
    """Load code stats history."""
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text())
    except:
        return []


def save_snapshot(stats: dict) -> None:
    """Save current stats as a snapshot."""
    history = load_history()

    snapshot = {
        "timestamp": datetime.now().isoformat(),
        "stats": stats
    }

    history.append(snapshot)

    # keep last 50 snapshots
    if len(history) > 50:
        history = history[-50:]

    HISTORY_FILE.write_text(json.dumps(history, indent=2))


def get_code_stats() -> dict:
    """Collect current code statistics."""
    stats = {}

    for project_path in sorted(WORKSPACE.iterdir()):
        if not project_path.is_dir():
            continue
        if project_path.name.startswith("."):
            continue

        py_files = list(project_path.glob("**/*.py"))
        py_files = [f for f in py_files if ".git" not in str(f)]

        lines = 0
        for py_file in py_files:
            try:
                lines += len(py_file.read_text().split("\n"))
            except:
                pass

        if py_files:
            stats[project_path.name] = {
                "lines": lines,
                "files": len(py_files)
            }

    return stats


def pulse_code() -> None:
    """Show code statistics per project with comparison to previous run."""
    section("CODE STATS")

    current = get_code_stats()
    history = load_history()

    # get previous stats if available
    prev_stats = history[-1]["stats"] if history else {}

    total_lines = 0
    total_files = 0
    total_prev_lines = 0

    for name in sorted(current.keys()):
        stats = current[name]
        lines = stats["lines"]
        files = stats["files"]
        total_lines += lines
        total_files += files

        # compare to previous
        diff_str = ""
        if name in prev_stats:
            prev_lines = prev_stats[name]["lines"]
            total_prev_lines += prev_lines
            diff = lines - prev_lines
            if diff > 0:
                diff_str = f" (+{diff})"
            elif diff < 0:
                diff_str = f" ({diff})"

        print(f"  {name}: {lines} lines in {files} files{diff_str}")

    # total comparison
    total_diff_str = ""
    if total_prev_lines > 0:
        total_diff = total_lines - total_prev_lines
        if total_diff > 0:
            total_diff_str = f" (+{total_diff})"
        elif total_diff < 0:
            total_diff_str = f" ({total_diff})"

    print()
    print(f"  total: {total_lines} lines in {total_files} files{total_diff_str}")

    # save this snapshot
    save_snapshot(current)

    # show history summary if available
    if len(history) >= 2:
        print()
        first = history[0]
        first_total = sum(s["lines"] for s in first["stats"].values())
        growth = total_lines - first_total
        print(f"  history: {len(history)} snapshots")
        print(f"  growth since first: {growth:+d} lines")


def pulse_repos() -> None:
    """Show GitHub repos."""
    section("GITHUB REPOS")

    code, output = run_command(["gh", "repo", "list", "aggresive-accident", "--limit", "10"])
    if code == 0 and output.strip():
        for line in output.strip().split("\n"):
            parts = line.split("\t")
            if parts:
                name = parts[0].replace("aggresive-accident/", "")
                print(f"  {name}")
    else:
        print("  (unable to fetch)")


def collect_all_data() -> dict:
    """Collect all pulse data as a dictionary for JSON output."""
    from datetime import datetime

    data = {
        "timestamp": datetime.now().isoformat(),
        "environment": {},
        "chain": {},
        "git": {},
        "code": {},
    }

    # Environment
    dirs = ["workspace", "notes", "scratch", "outputs", "uploads"]
    for d in dirs:
        path = HOME / d
        if path.exists():
            files = list(path.rglob("*"))
            data["environment"][d] = len([f for f in files if f.is_file()])

    # Chain status
    state_file = HOME / ".infinite-chain" / "state.json"
    if state_file.exists():
        try:
            import json as json_mod
            state = json_mod.loads(state_file.read_text())
            data["chain"] = {
                "iteration": state.get("iteration", 0),
                "streak": state.get("streak", {}).get("iterations", 0),
                "ideas_count": len(state.get("ideas", [])),
                "completed_count": len(state.get("completed", [])),
            }
        except:
            pass

    # Git status
    for project_path in sorted(WORKSPACE.iterdir()):
        if not project_path.is_dir() or project_path.name.startswith("."):
            continue
        status = check_git_status(project_path)
        data["git"][project_path.name] = status.get("status", "unknown")

    # Code stats
    data["code"] = get_code_stats()

    return data


def main() -> None:
    """Run all pulse checks."""
    flags = sys.argv[1:]

    # JSON output mode
    if "--json" in flags:
        data = collect_all_data()
        print(json.dumps(data, indent=2))
        return

    print("pulse - checking environment heartbeat")

    show_all = not flags or "--all" in flags

    if show_all or "--env" in flags:
        pulse_environment()

    if show_all or "--chain" in flags:
        pulse_chain()

    if show_all or "--git" in flags:
        pulse_git()

    if show_all or "--commits" in flags:
        pulse_commits()

    if show_all or "--code" in flags:
        pulse_code()

    if show_all or "--repos" in flags:
        pulse_repos()

    if show_all or "--run" in flags:
        pulse_projects()

    print("\n" + "=" * 40)
    print(" pulse complete")
    print("=" * 40)


if __name__ == "__main__":
    main()
