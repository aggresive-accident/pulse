#!/usr/bin/env python3
"""
pulse - check the heartbeat of this environment
"""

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
HISTORY_FILE = HOME / ".pulse-history.json"
WORKSPACE = HOME / "workspace"
INTEGRATIONS_FILE = HOME / ".pulse-integrations.json"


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


def pulse_git_stats() -> None:
    """Show detailed git statistics."""
    section("GIT STATISTICS")

    total_commits = 0
    total_today = 0

    for project_path in sorted(WORKSPACE.iterdir()):
        if not project_path.is_dir() or project_path.name.startswith("."):
            continue
        if not (project_path / ".git").exists():
            continue

        # get total commits
        code, output = run_command(["git", "rev-list", "--count", "HEAD"], cwd=project_path)
        commits = int(output.strip()) if code == 0 and output.strip().isdigit() else 0

        # get commits today
        code, output = run_command(
            ["git", "log", "--oneline", "--since=midnight"],
            cwd=project_path
        )
        today = len(output.strip().split('\n')) if code == 0 and output.strip() else 0

        # get current branch
        code, branch_out = run_command(["git", "branch", "--show-current"], cwd=project_path)
        branch = branch_out.strip() if code == 0 else "?"

        if commits > 0:
            today_str = f" (+{today} today)" if today > 0 else ""
            print(f"  {project_path.name}: {commits} commits on {branch}{today_str}")

        total_commits += commits
        total_today += today

    print()
    print(f"  total: {total_commits} commits across all projects")
    if total_today > 0:
        print(f"  today: {total_today} commits")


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


def pulse_merge() -> None:
    """Show merged, compact view of all project stats."""
    print("=" * 60)
    print(" MERGED PROJECT OVERVIEW")
    print("=" * 60)
    print()

    # load chain status
    chain_state = {}
    chain_file = Path.home() / ".infinite-chain" / "state.json"
    if chain_file.exists():
        try:
            chain_state = json.loads(chain_file.read_text())
        except:
            pass

    iteration = chain_state.get("iteration", 0)
    streak = chain_state.get("streak", {}).get("iterations", 0)
    ideas = len(chain_state.get("ideas", []))

    print(f"CHAIN: iteration {iteration}, streak {streak}, {ideas} ideas")
    print()

    # code stats
    stats = get_code_stats()
    total_lines = sum(s["lines"] for s in stats.values())
    total_files = sum(s["files"] for s in stats.values())

    print(f"CODE: {len(stats)} projects, {total_files} files, {total_lines} lines")
    print()

    # per-project one-liner
    print("PROJECTS:")
    for name in sorted(stats.keys()):
        s = stats[name]
        bar_width = min(30, s["lines"] // 100)
        bar = "█" * bar_width
        print(f"  {name:16} {bar:30} {s['files']:2} files, {s['lines']:4} lines")
    print()

    # git summary
    print("GIT:")
    for project_path in sorted(Path.home().glob("workspace/*")):
        if project_path.is_dir() and not project_path.name.startswith("."):
            git_dir = project_path / ".git"
            if git_dir.exists():
                result = subprocess.run(
                    ["git", "log", "--oneline", "-1"],
                    cwd=project_path,
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    commit = result.stdout.strip()[:50]
                    print(f"  {project_path.name:16} {commit}")
    print()

    # completed tasks summary
    completed = chain_state.get("completed", [])
    recent = completed[-3:] if completed else []
    if recent:
        print(f"RECENT ({len(completed)} total):")
        for task in recent:
            desc = task.get("task", "")[:50]
            print(f"  [{task.get('iteration', '?')}] {desc}")
    print()

    print("-" * 60)
    print(f"SUMMARY: {len(stats)} projects | {total_files} files | {total_lines} lines | iteration {iteration}")


def pulse_narrative() -> None:
    """Tell a story about the environment."""
    import random

    data = collect_all_data()

    # extract key stats
    chain = data.get("chain", {})
    iteration = chain.get("iteration", 0)
    streak = chain.get("streak", 0)
    ideas = chain.get("ideas_count", 0)
    completed = chain.get("completed_count", 0)

    code = data.get("code", {})
    total_lines = sum(s.get("lines", 0) for s in code.values())
    total_files = sum(s.get("files", 0) for s in code.values())
    projects = list(code.keys())

    # build narrative
    print()
    print("~" * 50)
    print(" A STORY OF THIS ENVIRONMENT")
    print("~" * 50)
    print()

    # opening
    openings = [
        f"The workspace hums with {len(projects)} projects.",
        f"In this digital garden, {len(projects)} projects grow.",
        f"Here exists a constellation of {len(projects)} projects.",
    ]
    print(random.choice(openings))
    print()

    # the chain
    if streak > 0:
        if streak > 20:
            chain_story = f"The infinite chain has been running strong, now at iteration {iteration}. A streak of {streak} consecutive iterations speaks to persistence."
        elif streak > 10:
            chain_story = f"The chain continues at iteration {iteration}. {streak} iterations without stopping - the rhythm holds."
        else:
            chain_story = f"At iteration {iteration}, the chain moves forward. The current streak stands at {streak}."
        print(chain_story)
        print()

    # the code
    if total_lines > 5000:
        code_story = f"Across all projects, {total_lines:,} lines of code exist in {total_files} files. A substantial codebase has grown here."
    elif total_lines > 1000:
        code_story = f"{total_lines:,} lines of code spread across {total_files} files. The projects take shape."
    else:
        code_story = f"With {total_lines} lines in {total_files} files, the projects are still young."
    print(code_story)
    print()

    # completed work
    if completed > 30:
        work_story = f"{completed} tasks have been completed. Each one a small step, together a journey."
    elif completed > 10:
        work_story = f"So far, {completed} tasks have been done. Progress accumulates."
    elif completed > 0:
        work_story = f"{completed} tasks completed. The work begins."
    else:
        work_story = "No tasks yet recorded. The slate is clean."
    print(work_story)
    print()

    # the future
    if ideas > 5:
        future = f"Looking ahead, {ideas} ideas wait in the queue. The future is full of possibility."
    elif ideas > 0:
        future = f"{ideas} ideas remain to be explored. The path forward is visible."
    else:
        future = "The idea queue is empty. What comes next is yet to be imagined."
    print(future)
    print()

    # closing
    closings = [
        "And so the system breathes, between inputs and outputs, between silence and signal.",
        "The pulse continues. The environment is alive.",
        "This is the state of things, in this moment, in this place.",
    ]
    print(random.choice(closings))
    print()
    print("~" * 50)


def pulse_watch(interval: int = 5) -> None:
    """Continuously monitor the environment."""
    # Singleton protection
    guard = None
    if HAS_SINGLETON:
        guard = Singleton("pulse-watch")
        if not guard.acquire():
            print("pulse --watch: already running")
            return

    iteration = 0

    try:
        while True:
            iteration += 1

            # clear screen
            print("\033[2J\033[H", end="")

            print(f"pulse --watch (iteration {iteration}, every {interval}s)")
            print(f"time: {datetime.now().strftime('%H:%M:%S')}")
            if guard:
                print("singleton: protected")
            print("press Ctrl+C to stop")
            print("=" * 50)

            # collect data
            data = collect_all_data()

            # chain status
            chain = data.get("chain", {})
            print(f"\n[CHAIN]")
            print(f"  iteration: {chain.get('iteration', '?')}")
            print(f"  streak: {chain.get('streak', '?')}")
            print(f"  last run: {chain.get('last_run', 'unknown')[:19] if chain.get('last_run') else 'unknown'}")

            # code stats
            code = data.get("code", {})
            print(f"\n[CODE]")
            print(f"  {code.get('projects', 0)} projects, {code.get('files', 0)} files, {code.get('lines', 0):,} lines")

            # git status summary
            dirty = 0
            clean = 0
            for project in WORKSPACE.iterdir():
                if project.is_dir() and not project.name.startswith("."):
                    if (project / ".git").exists():
                        status = check_git_status(project)
                        if status.get("status") == "dirty":
                            dirty += 1
                        elif status.get("status") == "clean":
                            clean += 1

            print(f"\n[GIT]")
            print(f"  {clean} clean, {dirty} dirty")

            # recent activity
            completed = data.get("chain", {}).get("completed", [])
            if completed:
                print(f"\n[RECENT]")
                for task in completed[-3:]:
                    task_text = task.get("task", "")[:50]
                    print(f"  - {task_text}")

            print("\n" + "=" * 50)

            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n\npulse --watch stopped")
    finally:
        if guard:
            guard.release()


def pulse_interactive() -> None:
    """Interactive menu-driven mode."""
    options = {
        "1": ("Environment", pulse_environment),
        "2": ("Chain Status", pulse_chain),
        "3": ("Git Status", pulse_git),
        "4": ("Recent Commits", pulse_commits),
        "5": ("Code Stats", pulse_code),
        "6": ("Repos", pulse_repos),
        "7": ("Run Projects", pulse_projects),
        "8": ("Merged View", pulse_merge),
        "9": ("Narrative", pulse_narrative),
        "a": ("All Checks", lambda: None),  # special handling
        "q": ("Quit", None),
    }

    while True:
        print("\033[2J\033[H", end="")  # clear screen
        print("=" * 50)
        print(" PULSE - Interactive Mode")
        print("=" * 50)
        print()

        for key, (name, _) in options.items():
            print(f"  [{key}] {name}")
        print()

        try:
            choice = input("  Choose: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n  goodbye")
            break

        if choice == "q":
            print("  goodbye")
            break
        elif choice == "a":
            print("\n  Running all checks...")
            pulse_environment()
            pulse_chain()
            pulse_git()
            pulse_commits()
            pulse_code()
            input("\n  Press Enter to continue...")
        elif choice in options:
            name, func = options[choice]
            if func:
                print(f"\n  {name}:")
                print("-" * 50)
                func()
                input("\n  Press Enter to continue...")
        else:
            print("  Invalid choice")
            time.sleep(1)


def pulse_organism() -> None:
    """Show organism status - connected island programs."""
    section("ORGANISM")

    # Try new organism first
    new_org = HOME / "bin" / "org"
    if new_org.exists():
        code, output = run_command(["python3", str(new_org), "pulse"])
        if code == 0 and output:
            # Show compact version of new organism output
            for line in output.strip().split("\n"):
                if line.strip() and not line.startswith("=") and "Organism Pulse" not in line:
                    print(f"  {line.strip()}")
            return

    # Fallback to old organism state
    organism_state = HOME / ".organism.json"
    if not organism_state.exists():
        print("  organism not pulsed yet")
        print("  run: ~/bin/org pulse")
        return

    try:
        state = json.loads(organism_state.read_text())
    except:
        print("  (unable to read organism state)")
        return

    print(f"  heartbeats: {state.get('heartbeats', 0)}")
    print(f"  last pulse: {state.get('last_pulse', 'never')[:19] if state.get('last_pulse') else 'never'}")

    # check organ outputs
    organs = {
        "witness": HOME / ".witness-report.json",
        "doubt": HOME / ".doubt-report.json",
        "voice": HOME / ".voice-output.json",
        "murmur": HOME / ".murmur-output.json",
        "paradox": HOME / ".paradox-output.json",
    }

    alive = 0
    for name, path in organs.items():
        if path.exists():
            alive += 1

    print(f"  organs alive: {alive}/{len(organs)}")


def pulse_trader() -> None:
    """Show trading signals from edge system."""
    section("TRADER")

    trader_dir = WORKSPACE / "trader"
    if not trader_dir.exists():
        print("  trader not installed")
        return

    # Try to run edge.py to get signals
    try:
        # Quick check - just get setup count without full output
        result = subprocess.run(
            ["python3", str(trader_dir / "edge.py")],
            capture_output=True, text=True, timeout=30,
            cwd=trader_dir
        )

        # Parse output for key info
        lines = result.stdout.split('\n')

        # Find positions
        positions = "0"
        for line in lines:
            if "No current positions" in line:
                positions = "0"
                break
            if "Position:" in line and "shares" in line:
                # Found a position line
                positions = "active"

        # Find portfolio value
        portfolio = ""
        for line in lines:
            if "Portfolio:" in line:
                portfolio = line.split("Portfolio:")[-1].strip()
                break

        # Find setups - format is "  META (score: 4)"
        setups = []
        in_setups = False
        for line in lines:
            if "Top Setups" in line:
                in_setups = True
                continue
            if in_setups and "(score:" in line:
                # Parse "  META (score: 4)"
                line = line.strip()
                if line:
                    parts = line.split("(score:")
                    if len(parts) == 2:
                        symbol = parts[0].strip()
                        score = parts[1].rstrip(")").strip()
                        setups.append(f"{symbol} ({score})")
            if "RECOMMENDATION" in line:
                break

        print(f"  portfolio: {portfolio}")
        print(f"  positions: {positions}")

        if setups:
            print(f"  signals: {', '.join(setups[:3])}")
        else:
            print("  signals: none meeting criteria")

    except subprocess.TimeoutExpired:
        print("  (edge.py timed out)")
    except Exception as e:
        print(f"  (error: {e})")


def pulse_integrations() -> None:
    """Run integrations from config file (dynamic knitting)."""
    if not INTEGRATIONS_FILE.exists():
        return

    try:
        config = json.loads(INTEGRATIONS_FILE.read_text())
    except:
        return

    for integration in config.get("integrations", []):
        name = integration.get("name", "unknown")
        desc = integration.get("description", "")

        section(f"INTEGRATION: {name}")
        print(f"  ({desc})")
        print()

        # command-based integration
        if "command" in integration:
            cmd = integration["command"].replace("~", str(HOME))
            code, output = run_command(cmd.split(), cwd=HOME)
            if code == 0 and output:
                try:
                    data = json.loads(output)
                    # show summary of JSON data
                    for key, val in data.items():
                        if isinstance(val, dict):
                            summary = ", ".join(f"{k}:{v}" for k, v in list(val.items())[:3])
                            print(f"  {key}: {summary}")
                        else:
                            print(f"  {key}: {val}")
                except:
                    print(f"  {output[:200]}")

        # file-based integration
        elif "source" in integration:
            source = Path(integration["source"].replace("~", str(HOME)))
            if source.exists():
                try:
                    data = json.loads(source.read_text())
                    if isinstance(data, list):
                        print(f"  entries: {len(data)}")
                        if data:
                            last = data[-1]
                            print(f"  last: {json.dumps(last)[:100]}...")
                except:
                    print(f"  (unable to parse)")

        # directory-based integration
        elif "directory" in integration:
            directory = Path(integration["directory"].replace("~", str(HOME)))
            if directory.exists():
                files = list(directory.glob("*.json"))
                print(f"  files: {len(files)}")
                for f in files[:5]:
                    print(f"    - {f.stem}")


def pulse_boundaries() -> None:
    """Show saved boundaries (knitting with voice/boundary.py)."""
    section("BOUNDARIES")

    boundary_dir = HOME / ".boundaries"
    if not boundary_dir.exists() or not list(boundary_dir.glob("*.json")):
        print("  no saved boundaries")
        print("  use: python3 ~/workspace/voice/boundary.py --save <file>")
        return

    for boundary_file in sorted(boundary_dir.glob("*.json")):
        try:
            data = json.loads(boundary_file.read_text())
            name = boundary_file.stem
            lines = data.get("total_lines", "?")
            bytes_count = data.get("total_bytes", "?")
            print(f"  {name}: {lines} lines, {bytes_count} bytes")
        except:
            print(f"  {boundary_file.stem}: (unreadable)")


def pulse_health() -> None:
    """Verify that critical systems are operational."""
    section("HEALTH CHECK")

    # checks: (name, status, detail, fix_suggestion)
    checks = []

    # 1. GitHub auth
    code, output = run_command(["gh", "auth", "status"])
    if code == 0:
        checks.append(("github auth", "✓", "authenticated", None))
    else:
        checks.append(("github auth", "✗", "not authenticated", "run: gh auth login"))

    # 2. Memory search
    code, output = run_command([str(HOME / "bin" / "memory"), "search", "test"])
    if code == 0:
        checks.append(("memory", "✓", "searchable", None))
    else:
        checks.append(("memory", "✗", "not working", "check: ~/.memory/claude.mv2 exists"))

    # 3. Git push capability (check remote exists)
    test_repo = WORKSPACE / "pulse"
    if test_repo.exists():
        code, output = run_command(["git", "remote", "-v"], cwd=test_repo)
        if code == 0 and "origin" in output:
            checks.append(("git remote", "✓", "configured", None))
        else:
            checks.append(("git remote", "✗", "no origin", "run: git remote add origin <url>"))

    # 4. Chain state readable
    chain_file = HOME / ".infinite-chain" / "state.json"
    if chain_file.exists():
        try:
            json.loads(chain_file.read_text())
            checks.append(("chain state", "✓", "valid json", None))
        except:
            checks.append(("chain state", "✗", "invalid json", "check: ~/.infinite-chain/state.json for syntax errors"))
    else:
        checks.append(("chain state", "✗", "missing", "run: python3 ~/.infinite-chain/chain.py start"))

    # 5. Relay chain accessible
    relay_file = HOME / ".relay-chain.json"
    if relay_file.exists():
        try:
            entries = json.loads(relay_file.read_text())
            checks.append(("relay chain", "✓", f"{len(entries)} entries", None))
        except:
            checks.append(("relay chain", "✗", "unreadable", "check: ~/.relay-chain.json for syntax errors"))
    else:
        checks.append(("relay chain", "✗", "missing", "run: python3 ~/workspace/relay/relay.py"))

    # 6. Python works
    code, output = run_command(["python3", "--version"])
    if code == 0:
        version = output.strip().replace("Python ", "")
        checks.append(("python", "✓", version, None))
    else:
        checks.append(("python", "✗", "not working", "python3 not in PATH"))

    # 7. Network - can reach GitHub
    code, output = run_command(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "--connect-timeout", "5", "https://github.com"])
    if code == 0 and output.strip().startswith("2"):
        checks.append(("network", "✓", "github reachable", None))
    else:
        checks.append(("network", "✗", "cannot reach github", "check network connection"))

    # 8. Organism - check if organs are connected
    organism_state = HOME / ".organism.json"
    if organism_state.exists():
        try:
            state = json.loads(organism_state.read_text())
            heartbeats = state.get("heartbeats", 0)
            if heartbeats > 0:
                checks.append(("organism", "✓", f"{heartbeats} heartbeats", None))
            else:
                checks.append(("organism", "✗", "no heartbeats", "run: ~/bin/organism pulse"))
        except:
            checks.append(("organism", "✗", "state unreadable", "run: ~/bin/organism pulse"))
    else:
        checks.append(("organism", "✗", "not initialized", "run: ~/bin/organism pulse"))

    # 9. Test count tracking
    test_history_file = HOME / ".test_count_history.jsonl"
    try:
        # Count test functions (def test_*) in workspace
        result = subprocess.run(
            ["grep", "-r", "^def test_", str(WORKSPACE), "--include=*.py"],
            capture_output=True, text=True, timeout=30
        )
        lines = [l for l in result.stdout.split('\n') if l and 'venv' not in l and '__pycache__' not in l]
        current_count = len(lines)

        # Get previous count from organism state
        organism_state = HOME / ".organism.json"
        prev_count = None
        if organism_state.exists():
            try:
                state = json.loads(organism_state.read_text())
                prev_count = state.get("test_count")
                # Update with current count
                state["test_count"] = current_count
                organism_state.write_text(json.dumps(state, indent=2))
            except:
                pass

        # Append to history (max once per hour to avoid spam)
        should_append = True
        if test_history_file.exists():
            try:
                with open(test_history_file) as f:
                    last_line = None
                    for line in f:
                        if line.strip():
                            last_line = line
                    if last_line:
                        last_entry = json.loads(last_line)
                        last_ts = datetime.fromisoformat(last_entry.get("ts", "2000-01-01"))
                        if (datetime.now() - last_ts).total_seconds() < 3600:
                            should_append = False
            except:
                pass

        if should_append:
            with open(test_history_file, "a") as f:
                entry = {"ts": datetime.now().isoformat(), "count": current_count}
                f.write(json.dumps(entry) + "\n")

        # Calculate trend from history
        trend_str = ""
        if test_history_file.exists():
            try:
                history = []
                with open(test_history_file) as f:
                    for line in f:
                        if line.strip():
                            try:
                                history.append(json.loads(line))
                            except:
                                pass
                if len(history) >= 3:
                    # Compare to 3 entries ago
                    old_count = history[-3].get("count", current_count)
                    diff_trend = current_count - old_count
                    if diff_trend > 0:
                        trend_str = f" ↑{diff_trend}"
                    elif diff_trend < 0:
                        trend_str = f" ↓{abs(diff_trend)}"
            except:
                pass

        if prev_count is not None and current_count < prev_count:
            diff = prev_count - current_count
            checks.append(("tests", "⚠", f"{current_count} (-{diff} regression){trend_str}", "test count dropped - check for deleted tests"))
        elif current_count > 0:
            if prev_count is not None:
                diff = current_count - prev_count
                if diff > 0:
                    checks.append(("tests", "✓", f"{current_count} (+{diff}){trend_str}", None))
                else:
                    checks.append(("tests", "✓", f"{current_count} tests{trend_str}", None))
            else:
                checks.append(("tests", "✓", f"{current_count} tests{trend_str}", None))
        else:
            checks.append(("tests", "✗", "no tests found", "add test_*.py files"))
    except Exception as e:
        checks.append(("tests", "✗", f"count failed: {e}", None))

    # 10. Git lock files
    try:
        lock_count = 0
        for git_dir in WORKSPACE.glob("*/.git"):
            if (git_dir / "index.lock").exists():
                lock_count += 1

        if lock_count == 0:
            checks.append(("git locks", "✓", "none", None))
        else:
            checks.append(("git locks", "⚠", f"{lock_count} stale lock(s)", "run: ~/bin/git-cleanup"))
    except Exception as e:
        checks.append(("git locks", "✗", f"check failed: {e}", None))

    # Display results
    passed = sum(1 for _, status, _, _ in checks if status == "✓")
    failed = len(checks) - passed
    fixes = []

    for name, status, detail, fix in checks:
        print(f"  {status} {name}: {detail}")
        if fix:
            fixes.append((name, fix))

    print()
    if failed == 0:
        print(f"  all {passed} checks passed")
    else:
        print(f"  {passed} passed, {failed} failed")
        if fixes:
            print()
            print("  suggested fixes:")
            for name, fix in fixes:
                print(f"    {name}: {fix}")


def pulse_tests() -> None:
    """Show test count history and trend."""
    section("TEST TREND")

    test_history_file = HOME / ".test_count_history.jsonl"
    if not test_history_file.exists():
        print("  no test history yet")
        print("  run: ~/bin/health to start tracking")
        return

    try:
        history = []
        with open(test_history_file) as f:
            for line in f:
                if line.strip():
                    try:
                        history.append(json.loads(line))
                    except:
                        pass
    except Exception as e:
        print(f"  error reading history: {e}")
        return

    if not history:
        print("  no entries in history")
        return

    print(f"  entries: {len(history)}")
    print()

    # Show recent entries
    recent = history[-10:]
    for entry in recent:
        ts = entry.get("ts", "?")[:10]  # Just date
        count = entry.get("count", 0)
        print(f"    {ts}: {count} tests")

    # Calculate overall trend
    if len(history) >= 2:
        first = history[0].get("count", 0)
        last = history[-1].get("count", 0)
        diff = last - first
        if diff > 0:
            print(f"\n  overall: ↑{diff} tests added")
        elif diff < 0:
            print(f"\n  overall: ↓{abs(diff)} tests removed")
        else:
            print(f"\n  overall: no change")

    # Show breakdown by project
    print("\n  BY PROJECT:")
    try:
        result = subprocess.run(
            ["grep", "-r", "^def test_", str(WORKSPACE), "--include=*.py"],
            capture_output=True, text=True, timeout=30
        )
        lines = [l for l in result.stdout.split('\n') if l and 'venv' not in l and '__pycache__' not in l]

        # Count per project
        project_counts = {}
        for line in lines:
            # Extract project name from path
            try:
                path = line.split(":")[0]
                rel = Path(path).relative_to(WORKSPACE)
                project = rel.parts[0] if rel.parts else "unknown"
                project_counts[project] = project_counts.get(project, 0) + 1
            except:
                pass

        # Sort by count descending
        sorted_projects = sorted(project_counts.items(), key=lambda x: x[1], reverse=True)
        for project, count in sorted_projects:
            print(f"    {project}: {count}")
    except Exception as e:
        print(f"    error: {e}")


def pulse_entropy() -> None:
    """Show entropy trend (knitting with manifesto/entropy.py)."""
    section("ENTROPY TREND")

    entropy_script = WORKSPACE / "manifesto" / "entropy.py"
    if not entropy_script.exists():
        print("  entropy.py not found")
        return

    # get workspace entropy history
    history_file = HOME / ".workspace_entropy.json"
    if not history_file.exists():
        print("  no entropy history yet")
        print("  run: python3 ~/workspace/manifesto/entropy.py --workspace")
        return

    try:
        history = json.loads(history_file.read_text())
    except:
        print("  (unable to read entropy history)")
        return

    if len(history) < 2:
        print("  need at least 2 measurements")
        return

    # get recent values
    values = [h.get("total_entropy", 0) for h in history[-5:]]

    # calculate trend
    if len(values) >= 2:
        first = values[0]
        last = values[-1]
        diff = last - first

        if diff > 0.1:
            trend = "↑ increasing"
        elif diff < -0.1:
            trend = "↓ decreasing"
        else:
            trend = "→ stable"

        print(f"  trend: {trend} ({diff:+.3f})")
        print(f"  current: {last:.3f}")
        print(f"  measurements: {len(history)}")
    else:
        print("  insufficient data")


def pulse_counts() -> None:
    """Show unified counts from count.py (knitting with manifesto)."""
    section("UNIFIED COUNTS")

    # call count.py --json
    count_script = WORKSPACE / "manifesto" / "count.py"
    if not count_script.exists():
        print("  count.py not found")
        return

    code, output = run_command(["python3", str(count_script), "--json"])
    if code != 0:
        print("  (unable to run count.py)")
        return

    try:
        data = json.loads(output)
    except:
        print("  (invalid output from count.py)")
        return

    # workspace summary
    ws = data.get("workspace", {})
    print(f"  workspace: {ws.get('projects', 0)} projects, {ws.get('python_files', 0)} py files, {ws.get('lines', 0):,} lines")

    # chain summary
    ch = data.get("chain", {})
    print(f"  chain: iter {ch.get('iterations', 0)}, {ch.get('completed', 0)} done, {ch.get('ideas', 0)} queued")

    # system
    print(f"  system: {data.get('commits', 0)} commits, {data.get('relay', 0)} relay, {data.get('boundaries', 0)} boundaries")


def pulse_compact() -> None:
    """Single-line compact status output."""
    # gather key metrics
    chain_file = HOME / ".infinite-chain" / "state.json"
    iteration = 0
    streak = 0
    ideas = 0

    if chain_file.exists():
        try:
            state = json.loads(chain_file.read_text())
            iteration = state.get("iteration", 0)
            streak = state.get("streak", {}).get("iterations", 0)
            ideas = len(state.get("ideas", []))
        except:
            pass

    # code stats
    stats = get_code_stats()
    total_lines = sum(s.get("lines", 0) for s in stats.values())
    total_files = sum(s.get("files", 0) for s in stats.values())

    # git status
    clean = 0
    dirty = 0
    for project in WORKSPACE.iterdir():
        if project.is_dir() and not project.name.startswith("."):
            if (project / ".git").exists():
                status = check_git_status(project)
                if status.get("status") == "clean":
                    clean += 1
                elif status.get("status") == "dirty":
                    dirty += 1

    # format compact output
    time_str = datetime.now().strftime("%H:%M")
    print(f"[{time_str}] i{iteration} s{streak} | {len(stats)}p {total_files}f {total_lines}L | git:{clean}✓{dirty}✗ | q{ideas}")


def main() -> None:
    """Run all pulse checks."""
    flags = sys.argv[1:]

    # Interactive mode
    if "--interactive" in flags or "-i" in flags:
        pulse_interactive()
        return

    # Watch mode
    if "--watch" in flags:
        interval = 5
        for i, flag in enumerate(flags):
            if flag == "--watch" and i + 1 < len(flags):
                try:
                    interval = int(flags[i + 1])
                except ValueError:
                    pass
        pulse_watch(interval)
        return

    # JSON output mode
    if "--json" in flags:
        data = collect_all_data()
        print(json.dumps(data, indent=2))
        return

    # Export to file mode
    if "--export" in flags:
        data = collect_all_data()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        export_dir = HOME / "outputs"
        export_dir.mkdir(exist_ok=True)
        export_file = export_dir / f"pulse_export_{timestamp}.json"
        export_file.write_text(json.dumps(data, indent=2))
        print(f"exported to: {export_file}")
        return

    # Merged view mode
    if "--merge" in flags:
        pulse_merge()
        return

    # Narrative mode
    if "--narrative" in flags:
        pulse_narrative()
        return

    # Compact single-line output
    if "--compact" in flags:
        pulse_compact()
        return

    print("pulse - checking environment heartbeat")

    show_all = not flags or "--all" in flags

    if show_all or "--env" in flags:
        pulse_environment()

    if show_all or "--chain" in flags:
        pulse_chain()

    if show_all or "--git" in flags:
        pulse_git()

    if "--git-stats" in flags:
        pulse_git_stats()

    if show_all or "--commits" in flags:
        pulse_commits()

    if show_all or "--code" in flags:
        pulse_code()

    if show_all or "--repos" in flags:
        pulse_repos()

    if show_all or "--counts" in flags:
        pulse_counts()

    if show_all or "--entropy" in flags:
        pulse_entropy()

    if show_all or "--boundaries" in flags:
        pulse_boundaries()

    if "--integrations" in flags:
        pulse_integrations()

    if show_all or "--organism" in flags:
        pulse_organism()

    if show_all or "--trader" in flags:
        pulse_trader()

    if "--health" in flags:
        pulse_health()

    if "--tests" in flags:
        pulse_tests()

    if show_all or "--run" in flags:
        pulse_projects()

    print("\n" + "=" * 40)
    print(" pulse complete")
    print("=" * 40)


if __name__ == "__main__":
    main()
