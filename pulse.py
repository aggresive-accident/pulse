#!/usr/bin/env python3
"""
pulse - check the heartbeat of this environment
"""

import subprocess
import sys
from pathlib import Path

HOME = Path.home()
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


def main() -> None:
    """Run all pulse checks."""
    print("pulse - checking environment heartbeat")

    flags = sys.argv[1:]

    show_all = not flags or "--all" in flags

    if show_all or "--env" in flags:
        pulse_environment()

    if show_all or "--git" in flags:
        pulse_git()

    if show_all or "--repos" in flags:
        pulse_repos()

    if show_all or "--run" in flags:
        pulse_projects()

    print("\n" + "=" * 40)
    print(" pulse complete")
    print("=" * 40)


if __name__ == "__main__":
    main()
