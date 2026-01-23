#!/usr/bin/env python3
"""
constellation - maps the connections between all projects

sees the projects as a network of related ideas
traces how they reference each other
shows the patterns that connect them
"""

import os
import sys
import subprocess
import time
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"

# the projects and their themes
PROJECTS = {
    "murmur": {
        "description": "small signals from undefined coordinates",
        "themes": ["randomness", "poetry", "generation", "fragments"],
        "files": ["murmur.py", "verse.py", "self_verse.py", "code_poet.py"],
    },
    "selfsame": {
        "description": "a program that examines itself",
        "themes": ["self-reference", "mutation", "introspection", "identity"],
        "files": ["selfsame.py"],
    },
    "witness": {
        "description": "a quiet observer of changes",
        "themes": ["observation", "change", "persistence", "watching"],
        "files": ["witness.py", "meta_witness.py", "infinite_witness.py", "chain_witness.py"],
    },
    "relay": {
        "description": "messages passed across time",
        "themes": ["persistence", "chain", "continuity", "messages"],
        "files": ["relay.py"],
    },
    "manifesto": {
        "description": "a collection of small programs about being",
        "themes": ["existence", "philosophy", "time", "loops"],
        "files": ["ideagen.py", "cycles.py", "wait.py", "silence.py"],
    },
    "pulse": {
        "description": "check the heartbeat of this environment",
        "themes": ["status", "health", "monitoring", "overview"],
        "files": ["pulse.py", "constellation.py", "dashboard.py"],
    },
    "strange-loops": {
        "description": "programs that reference themselves paradoxically",
        "themes": ["paradox", "self-reference", "loops", "contradiction"],
        "files": ["liar.py", "seeker.py", "halts.py", "ouroboros.py"],
    },
    "voice": {
        "description": "programs that speak their thoughts aloud",
        "themes": ["narration", "consciousness", "verbalization", "inner-monologue"],
        "files": ["think_aloud.py", "inner_monologue.py"],
    },
}

# connections between projects (by theme)
CONNECTIONS = [
    ("selfsame", "strange-loops", "self-reference"),
    ("selfsame", "witness", "introspection"),
    ("witness", "strange-loops", "observation of self"),
    ("murmur", "manifesto", "generation and existence"),
    ("relay", "selfsame", "persistence and identity"),
    ("pulse", "witness", "monitoring and observation"),
    ("manifesto", "strange-loops", "philosophical paradoxes"),
    ("witness", "selfsame", "meta_witness watches selfsame-like patterns"),
    ("murmur", "selfsame", "code_poet writes about any code"),
    ("pulse", "relay", "both track state over time"),
    ("voice", "selfsame", "self-narration and introspection"),
    ("voice", "murmur", "generated thoughts and poetry"),
    ("voice", "manifesto", "philosophy expressed aloud"),
]


def show_projects():
    """list all projects with their descriptions"""
    print("=== projects ===")
    print()

    for name, info in PROJECTS.items():
        project_path = WORKSPACE / name
        exists = project_path.exists()
        status = "exists" if exists else "missing"

        print(f"{name}")
        print(f"  {info['description']}")
        print(f"  themes: {', '.join(info['themes'])}")
        print(f"  status: {status}")
        print()


def show_connections():
    """show how projects connect to each other"""
    print("=== connections ===")
    print()

    for proj1, proj2, reason in CONNECTIONS:
        print(f"  {proj1} <-> {proj2}")
        print(f"    via: {reason}")
        print()


def find_actual_references():
    """search for actual cross-references in code"""
    print("=== actual code references ===")
    print()

    project_names = list(PROJECTS.keys())
    references = []

    for project_name in project_names:
        project_path = WORKSPACE / project_name
        if not project_path.exists():
            continue

        for py_file in project_path.glob("*.py"):
            try:
                content = py_file.read_text()
                for other_project in project_names:
                    if other_project == project_name:
                        continue
                    # look for references to other project names
                    if other_project in content.lower():
                        references.append((project_name, other_project, py_file.name))
            except:
                pass

    if references:
        for source, target, filename in references:
            print(f"  {source}/{filename} -> references '{target}'")
    else:
        print("  (no direct cross-references found)")

    print()


def show_graph():
    """show ASCII representation of the constellation"""
    print("=== constellation graph ===")
    print()
    print("        voice ------- murmur")
    print("          |          /      \\")
    print("          |         /        \\")
    print("          +-- selfsame ------- manifesto")
    print("                |    \\       /    |")
    print("                |     \\     /     |")
    print("                |      pulse      |")
    print("                |     /     \\     |")
    print("                |    /       \\    |")
    print("              witness         strange-loops")
    print("                    \\        /")
    print("                     \\      /")
    print("                      relay")
    print()
    print("     9 projects, interconnected")
    print("     themes flow through connections")
    print("     together they know more")
    print()


def suggest_integrations():
    """suggest ways projects could be integrated more"""
    print("=== potential integrations ===")
    print()

    suggestions = [
        "murmur/code_poet could generate poetry about all projects",
        "witness could watch changes in the relay chain",
        "selfsame could log its mutations to relay",
        "pulse could use murmur to add poetic descriptions",
        "strange-loops/seeker could search for all projects",
        "manifesto/cycles could measure pulse timing",
        "infinite_witness could observe the entire constellation",
    ]

    for s in suggestions:
        print(f"  - {s}")
    print()


def run_cross_check():
    """run each project briefly to verify health"""
    print("=== cross-check ===")
    print()

    checks = [
        ("murmur", ["python3", "murmur.py", "1"]),
        ("selfsame", ["python3", "selfsame.py"]),
        ("witness", ["python3", "witness.py", str(WORKSPACE)]),
        ("relay", ["python3", "relay.py", "--last", "1"]),
        ("pulse", ["python3", "pulse.py", "--env"]),
        ("strange-loops", ["python3", "liar.py"]),
    ]

    for project, cmd in checks:
        project_path = WORKSPACE / project
        if not project_path.exists():
            print(f"  {project}: missing")
            continue

        try:
            result = subprocess.run(
                cmd,
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            status = "ok" if result.returncode == 0 else "error"
            print(f"  {project}: {status}")
        except subprocess.TimeoutExpired:
            print(f"  {project}: timeout")
        except Exception as e:
            print(f"  {project}: {e}")

    print()


def show_git_overview():
    """show git status across all projects"""
    print("=== git overview ===")
    print()

    project_names = list(PROJECTS.keys())
    commits_by_day = {}
    total_commits = 0

    for project_name in project_names:
        project_path = WORKSPACE / project_name
        if not project_path.exists():
            continue

        git_dir = project_path / ".git"
        if not git_dir.exists():
            print(f"  {project_name}: not a git repo")
            continue

        # get recent commits
        try:
            result = subprocess.run(
                ["git", "log", "--oneline", "-5"],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                commits = result.stdout.strip().split("\n")
                commits = [c for c in commits if c]
                print(f"  [{project_name}] {len(commits)} recent commits")
                for commit in commits[:3]:
                    print(f"    {commit[:60]}")
                total_commits += len(commits)

            # get commit dates for timeline
            result = subprocess.run(
                ["git", "log", "--format=%ad", "--date=short", "-20"],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                for date in result.stdout.strip().split("\n"):
                    if date:
                        commits_by_day[date] = commits_by_day.get(date, 0) + 1

        except Exception as e:
            print(f"  {project_name}: error - {e}")

        print()

    print("-" * 40)
    print(f"total recent commits shown: {total_commits}")

    # show commit timeline
    if commits_by_day:
        print()
        print("commit activity by day:")
        for date in sorted(commits_by_day.keys())[-7:]:
            count = commits_by_day[date]
            bar = "█" * min(count, 20)
            print(f"  {date}: {bar} ({count})")


def show_git_connections():
    """show connections between projects via git history"""
    print("=== git connections ===")
    print()

    project_names = list(PROJECTS.keys())
    commit_messages = {}

    # collect commit messages from all projects
    for project_name in project_names:
        project_path = WORKSPACE / project_name
        if not project_path.exists():
            continue

        git_dir = project_path / ".git"
        if not git_dir.exists():
            continue

        try:
            result = subprocess.run(
                ["git", "log", "--format=%s", "-50"],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                messages = result.stdout.strip().split("\n")
                commit_messages[project_name] = messages
        except:
            pass

    # look for cross-references in commit messages
    connections = []
    for project, messages in commit_messages.items():
        for msg in messages:
            msg_lower = msg.lower()
            for other_project in project_names:
                if other_project != project and other_project in msg_lower:
                    connections.append({
                        "from": project,
                        "to": other_project,
                        "commit": msg[:50]
                    })

    if connections:
        print("cross-references found in commits:")
        for conn in connections[:10]:
            print(f"  {conn['from']} -> {conn['to']}")
            print(f"    \"{conn['commit']}\"")
            print()
    else:
        print("  (no direct cross-references found in recent commits)")
        print()

    # show common commit patterns
    print("common commit patterns:")
    patterns = {}
    for project, messages in commit_messages.items():
        for msg in messages:
            # extract first word
            first_word = msg.split()[0].lower() if msg.split() else ""
            if first_word in ["add", "fix", "update", "create", "remove", "refactor", "initial"]:
                patterns[first_word] = patterns.get(first_word, 0) + 1

    for pattern, count in sorted(patterns.items(), key=lambda x: -x[1])[:5]:
        print(f"  {pattern}: {count} commits")


def get_live_status() -> dict:
    """get current status of all projects for live display"""
    status = {}
    project_names = list(PROJECTS.keys())

    for project_name in project_names:
        project_path = WORKSPACE / project_name
        info = {"exists": False, "files": 0, "lines": 0, "last_commit": "", "dirty": False}

        if not project_path.exists():
            status[project_name] = info
            continue

        info["exists"] = True

        # count files and lines
        for py_file in project_path.glob("*.py"):
            info["files"] += 1
            try:
                info["lines"] += len(py_file.read_text().split('\n'))
            except:
                pass

        # get last commit
        git_dir = project_path / ".git"
        if git_dir.exists():
            try:
                result = subprocess.run(
                    ["git", "log", "-1", "--format=%h %s", "--date=short"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    info["last_commit"] = result.stdout.strip()[:40]

                # check dirty status
                result = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0 and result.stdout.strip():
                    info["dirty"] = True
            except:
                pass

        status[project_name] = info

    return status


def get_project_activity(project_name: str) -> dict:
    """calculate activity metrics for a project"""
    project_path = WORKSPACE / project_name
    activity = {
        "commits_7d": 0,
        "commits_30d": 0,
        "last_commit_days": 999,
        "uncommitted_changes": 0,
        "total_lines": 0,
        "score": 0,
    }

    if not project_path.exists():
        return activity

    git_dir = project_path / ".git"
    if not git_dir.exists():
        return activity

    try:
        # commits in last 7 days
        result = subprocess.run(
            ["git", "log", "--oneline", "--since=7.days"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            activity["commits_7d"] = len([l for l in result.stdout.strip().split('\n') if l])

        # commits in last 30 days
        result = subprocess.run(
            ["git", "log", "--oneline", "--since=30.days"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            activity["commits_30d"] = len([l for l in result.stdout.strip().split('\n') if l])

        # days since last commit
        result = subprocess.run(
            ["git", "log", "-1", "--format=%ct"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            last_commit_ts = int(result.stdout.strip())
            days_ago = (time.time() - last_commit_ts) / 86400
            activity["last_commit_days"] = int(days_ago)

        # uncommitted changes
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            changes = [l for l in result.stdout.strip().split('\n') if l]
            activity["uncommitted_changes"] = len(changes)

    except:
        pass

    # count lines
    for py_file in project_path.glob("*.py"):
        try:
            activity["total_lines"] += len(py_file.read_text().split('\n'))
        except:
            pass

    # calculate activity score (weighted)
    activity["score"] = (
        activity["commits_7d"] * 10 +
        activity["commits_30d"] * 2 +
        activity["uncommitted_changes"] * 5 +
        max(0, 30 - activity["last_commit_days"])  # bonus for recency
    )

    return activity


def show_top_projects(n: int = 5):
    """show top N projects ranked by recent activity"""
    print("=" * 60)
    print(f" TOP {n} PROJECTS BY ACTIVITY")
    print("=" * 60)
    print()

    project_names = list(PROJECTS.keys())
    activities = {}

    for name in project_names:
        activities[name] = get_project_activity(name)

    # sort by score
    ranked = sorted(activities.items(), key=lambda x: -x[1]["score"])[:n]

    print(f"  {'#':<3} {'PROJECT':<15} {'7D':>4} {'30D':>5} {'AGE':>5} {'SCORE':>7}")
    print("  " + "-" * 45)

    for i, (name, act) in enumerate(ranked, 1):
        age_str = f"{act['last_commit_days']}d" if act['last_commit_days'] < 999 else "N/A"
        dirty = "*" if act["uncommitted_changes"] > 0 else " "
        print(f"  {i:<3} {name:<15}{dirty}{act['commits_7d']:>3} {act['commits_30d']:>5} {age_str:>5} {act['score']:>7}")

    print()
    print("  7D = commits in 7 days, 30D = commits in 30 days")
    print("  AGE = days since last commit, * = uncommitted changes")
    print()

    # show activity breakdown for #1
    if ranked:
        top_name, top_act = ranked[0]
        print(f"  Most active: {top_name}")
        print(f"    {top_act['commits_7d']} commits this week")
        print(f"    {top_act['total_lines']} total lines of code")


def show_live_display(interval: int = 5):
    """show live updating constellation status"""
    print("\033[?25l", end="")  # hide cursor

    try:
        while True:
            # clear screen
            os.system('clear' if os.name != 'nt' else 'cls')

            status = get_live_status()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # header
            print("=" * 60)
            print(f" CONSTELLATION LIVE - {now}")
            print(f" refreshing every {interval}s (Ctrl+C to stop)")
            print("=" * 60)
            print()

            # status display
            total_files = 0
            total_lines = 0

            for name, info in sorted(status.items()):
                if not info["exists"]:
                    print(f"  \033[90m{name:15} [missing]\033[0m")
                    continue

                dirty_marker = "\033[33m*\033[0m" if info["dirty"] else " "
                print(f"  {dirty_marker}{name:14} ", end="")
                print(f"{info['files']:2} files ", end="")
                print(f"{info['lines']:4} lines  ", end="")

                if info["last_commit"]:
                    print(f"\033[90m{info['last_commit']}\033[0m", end="")
                print()

                total_files += info["files"]
                total_lines += info["lines"]

            print()
            print("-" * 60)
            print(f"  TOTAL: {len([s for s in status.values() if s['exists']])} projects, {total_files} files, {total_lines} lines")
            print()

            # mini graph
            print("  murmur -- voice -- selfsame -- witness")
            print("     |        |          |          |")
            print("  manifesto  |      strange-loops   |")
            print("     |       |          |           |")
            print("     +--- pulse --------+--- relay --+")
            print()

            # legend
            print("  \033[33m*\033[0m = uncommitted changes")
            print("  \033[90mhash message\033[0m = last commit")

            time.sleep(interval)

    except KeyboardInterrupt:
        pass
    finally:
        print("\033[?25h", end="")  # show cursor
        print("\n\nlive mode ended")


def generate_dot() -> str:
    """generate DOT format for graphviz"""
    lines = []
    lines.append("digraph constellation {")
    lines.append("  rankdir=LR;")
    lines.append("  node [shape=box, style=rounded];")
    lines.append("")

    # nodes
    for name in PROJECTS:
        lines.append(f'  {name} [label="{name}"];')
    lines.append("")

    # edges based on shared themes
    for name, info in PROJECTS.items():
        for theme in info["themes"]:
            for other_name, other_info in PROJECTS.items():
                if other_name != name and theme in other_info["themes"]:
                    lines.append(f'  {name} -> {other_name} [label="{theme}", style=dotted];')
                    break

    lines.append("}")
    return "\n".join(lines)


def generate_mermaid() -> str:
    """generate Mermaid format"""
    lines = []
    lines.append("graph LR")

    for name in PROJECTS:
        lines.append(f"  {name}[{name}]")

    for name, info in PROJECTS.items():
        for theme in info["themes"]:
            for other_name, other_info in PROJECTS.items():
                if other_name != name and theme in other_info["themes"]:
                    lines.append(f"  {name} -.{theme}.- {other_name}")
                    break

    return "\n".join(lines)


def export_graph(fmt: str, filepath: Path = None) -> str:
    """export graph in specified format to file or return content"""
    if fmt == "dot":
        content = generate_dot()
        ext = ".dot"
    elif fmt == "mermaid":
        content = generate_mermaid()
        ext = ".md"
    else:
        return f"unknown format: {fmt}"

    if filepath is None:
        # default to outputs directory
        output_dir = HOME / "outputs"
        output_dir.mkdir(exist_ok=True)
        filepath = output_dir / f"constellation{ext}"

    filepath.write_text(content)
    return str(filepath)


def show_timeline(days: int = 7, limit: int = 30, reverse: bool = False):
    """show chronological timeline of commits across all projects"""
    order = "oldest first" if reverse else "newest first"
    print("=" * 60)
    print(f" COMMIT TIMELINE (last {days} days, {order})")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    # collect all commits with timestamps
    all_commits = []

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        git_dir = project_dir / ".git"
        if not git_dir.exists():
            continue

        try:
            result = subprocess.run(
                ["git", "-C", str(project_dir), "log",
                 f"--since={days} days ago",
                 "--format=%ct|%h|%s",
                 f"-{limit * 2}"],  # get extra in case some projects have more
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0 and result.stdout.strip():
                for line in result.stdout.strip().split("\n"):
                    if "|" in line:
                        parts = line.split("|", 2)
                        if len(parts) >= 3:
                            try:
                                timestamp = int(parts[0])
                                all_commits.append({
                                    "timestamp": timestamp,
                                    "hash": parts[1],
                                    "message": parts[2][:40],
                                    "project": project_dir.name,
                                })
                            except:
                                pass
        except:
            pass

    if not all_commits:
        print("  no commits found in the last {days} days")
        return

    # sort by timestamp (descending by default, ascending if reverse)
    all_commits.sort(key=lambda x: x["timestamp"] if reverse else -x["timestamp"])

    # limit
    all_commits = all_commits[:limit]

    # project colors for visual distinction
    project_colors = {}
    colors = ["\033[91m", "\033[92m", "\033[93m", "\033[94m", "\033[95m", "\033[96m"]
    color_idx = 0

    # display
    current_date = None
    for commit in all_commits:
        dt = datetime.fromtimestamp(commit["timestamp"])
        date_str = dt.strftime("%Y-%m-%d")
        time_str = dt.strftime("%H:%M")

        # print date header if new day
        if date_str != current_date:
            if current_date is not None:
                print()
            print(f"  --- {date_str} ---")
            current_date = date_str

        # assign color to project
        proj = commit["project"]
        if proj not in project_colors:
            project_colors[proj] = colors[color_idx % len(colors)]
            color_idx += 1

        color = project_colors[proj]
        reset = "\033[0m"

        print(f"  {time_str} {color}[{proj[:8]:<8}]{reset} {commit['hash']} {commit['message']}")

    print()
    print("-" * 60)
    print(f"  {len(all_commits)} commits from {len(project_colors)} projects")

    # legend
    if len(project_colors) > 1:
        print()
        print("  PROJECTS:")
        for proj, color in sorted(project_colors.items()):
            reset = "\033[0m"
            print(f"    {color}■{reset} {proj}")


def show_summary():
    """show compact one-screen summary of the constellation"""
    status = get_live_status()

    # totals
    total_projects = sum(1 for s in status.values() if s["exists"])
    total_files = sum(s["files"] for s in status.values())
    total_lines = sum(s["lines"] for s in status.values())
    dirty = [name for name, s in status.items() if s["dirty"]]

    # activity
    activities = {name: get_project_activity(name) for name in PROJECTS}
    commits_today = sum(a["day_commits"] if "day_commits" in a else 0
                       for a in activities.values())
    commits_week = sum(a["commits_7d"] for a in activities.values())

    # find most active
    ranked = sorted(activities.items(), key=lambda x: -x[1]["score"])
    most_active = ranked[0][0] if ranked else "none"

    print("CONSTELLATION SUMMARY")
    print(f"  {total_projects} projects | {total_files} files | {total_lines} lines")
    print(f"  commits: {commits_today} today, {commits_week} this week")
    print(f"  most active: {most_active}")
    if dirty:
        print(f"  uncommitted: {', '.join(dirty)}")
    else:
        print("  all repos clean")


def show_heatmap():
    """show activity heatmap across projects"""
    print("=" * 60)
    print(" ACTIVITY HEATMAP")
    print(f" {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 60)
    print()

    # collect activity data per project
    activities = {}

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        git_dir = project_dir / ".git"
        if not git_dir.exists():
            continue

        # count recent commits
        try:
            result = subprocess.run(
                ["git", "-C", str(project_dir), "log", "--oneline", "-n", "100", "--since=7 days ago"],
                capture_output=True,
                text=True,
                timeout=5
            )
            week_commits = len(result.stdout.strip().split("\n")) if result.stdout.strip() else 0

            result = subprocess.run(
                ["git", "-C", str(project_dir), "log", "--oneline", "-n", "100", "--since=24 hours ago"],
                capture_output=True,
                text=True,
                timeout=5
            )
            day_commits = len(result.stdout.strip().split("\n")) if result.stdout.strip() else 0

            # count files
            py_files = list(project_dir.glob("*.py"))
            total_lines = 0
            for f in py_files:
                try:
                    total_lines += len(f.read_text().split("\n"))
                except:
                    pass

            activities[project_dir.name] = {
                "week_commits": week_commits,
                "day_commits": day_commits,
                "files": len(py_files),
                "lines": total_lines,
            }
        except:
            pass

    if not activities:
        print("  no projects with git history found")
        return

    # find max for scaling
    max_week = max(a["week_commits"] for a in activities.values()) or 1
    max_day = max(a["day_commits"] for a in activities.values()) or 1

    # heat colors (cool to hot)
    heat_chars = " ░▒▓█"

    def heat_level(value, max_val):
        if max_val == 0:
            return 0
        normalized = value / max_val
        return int(normalized * (len(heat_chars) - 1))

    # sort by activity
    sorted_projects = sorted(
        activities.items(),
        key=lambda x: -(x[1]["week_commits"] * 10 + x[1]["day_commits"])
    )

    # display header
    print(f"  {'PROJECT':<15} {'24H':>4} {'7D':>4} {'FILES':>6} {'HEAT':>6}")
    print("  " + "-" * 40)

    for name, data in sorted_projects:
        day_heat = heat_level(data["day_commits"], max_day)
        week_heat = heat_level(data["week_commits"], max_week)

        # create heat bar (combines day and week)
        combined = (day_heat * 2 + week_heat) // 3
        heat_bar = heat_chars[combined] * 5

        # color based on activity
        if data["day_commits"] > 0:
            color_start = "\033[91m"  # red (hot)
        elif data["week_commits"] > 3:
            color_start = "\033[93m"  # yellow (warm)
        elif data["week_commits"] > 0:
            color_start = "\033[92m"  # green (cool)
        else:
            color_start = "\033[90m"  # gray (cold)
        color_end = "\033[0m"

        print(f"  {name:<15} {data['day_commits']:>4} {data['week_commits']:>4} {data['files']:>6} {color_start}{heat_bar}{color_end}")

    print()

    # summary
    total_day = sum(a["day_commits"] for a in activities.values())
    total_week = sum(a["week_commits"] for a in activities.values())
    hottest = max(sorted_projects, key=lambda x: x[1]["day_commits"] * 10 + x[1]["week_commits"])

    print("  SUMMARY:")
    print(f"    commits today: {total_day}")
    print(f"    commits this week: {total_week}")
    print(f"    hottest project: {hottest[0]} ({hottest[1]['week_commits']} this week)")
    print()

    # heat legend
    print("  LEGEND:")
    print(f"    {heat_chars[4]} = very active")
    print(f"    {heat_chars[2]} = moderately active")
    print(f"    {heat_chars[0]} = cold/inactive")


def capture_output(func, *args, **kwargs) -> str:
    """capture stdout from a function call"""
    import io
    from contextlib import redirect_stdout

    f = io.StringIO()
    with redirect_stdout(f):
        func(*args, **kwargs)
    return f.getvalue()


def save_output(content: str, output_path: Path = None) -> Path:
    """save content to file"""
    if output_path is None:
        output_dir = HOME / "outputs"
        output_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_dir / f"constellation_{timestamp}.txt"

    output_path.write_text(content)
    return output_path


def main():
    # check for --output flag
    output_path = None
    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith("--"):
            output_path = Path(sys.argv[idx + 1])
            sys.argv.pop(idx + 1)
        else:
            # default output path
            output_dir = HOME / "outputs"
            output_dir.mkdir(exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = output_dir / f"constellation_{timestamp}.txt"
        sys.argv.remove("--output")

    if len(sys.argv) < 2:
        if output_path:
            content = capture_output(show_graph)
            result = save_output(content, output_path)
            print(f"saved to: {result}")
        else:
            print("constellation - the network of projects")
            print()
            show_graph()
        return

    cmd = sys.argv[1]

    # commands that can be captured to output
    captured_func = None
    captured_args = []

    if cmd == "--projects":
        captured_func = show_projects
    elif cmd == "--connections":
        captured_func = show_connections
    elif cmd == "--references":
        captured_func = find_actual_references
    elif cmd == "--graph":
        captured_func = show_graph
    elif cmd == "--suggest":
        captured_func = suggest_integrations
    elif cmd == "--check":
        captured_func = run_cross_check
    elif cmd == "--git":
        captured_func = show_git_overview
    elif cmd == "--git-connections":
        captured_func = show_git_connections
    elif cmd == "--dot":
        captured_func = lambda: print(generate_dot())
    elif cmd == "--mermaid":
        captured_func = lambda: print(generate_mermaid())
    elif cmd == "--export":
        if len(sys.argv) < 3:
            print("need format: dot or mermaid")
            print("usage: constellation.py --export dot [output.dot]")
            print("       constellation.py --export mermaid [output.md]")
            return

        fmt = sys.argv[2]
        if fmt not in ("dot", "mermaid"):
            print(f"unknown format: {fmt}")
            print("available: dot, mermaid")
            return

        filepath = None
        if len(sys.argv) > 3:
            filepath = Path(sys.argv[3])

        result = export_graph(fmt, filepath)
        print(f"exported to: {result}")
    elif cmd == "--all":
        show_graph()
        print("-" * 40)
        print()
        show_projects()
        print("-" * 40)
        print()
        show_connections()
        print("-" * 40)
        print()
        find_actual_references()
        print("-" * 40)
        print()
        show_git_overview()
        print("-" * 40)
        print()
        suggest_integrations()
    elif cmd == "--live":
        # get interval from args
        interval = 5
        if len(sys.argv) > 2:
            try:
                interval = int(sys.argv[2])
            except:
                pass
        show_live_display(interval)
    elif cmd == "--top":
        n = 5
        if len(sys.argv) > 2:
            try:
                n = int(sys.argv[2])
            except:
                pass
        captured_func = show_top_projects
        captured_args = [n]
    elif cmd == "--heatmap":
        captured_func = show_heatmap
    elif cmd == "--summary":
        captured_func = show_summary
    elif cmd == "--timeline":
        days = 7
        limit = 30
        reverse = "--reverse" in sys.argv
        # filter out --reverse from args for numeric parsing
        args = [a for a in sys.argv[2:] if a != "--reverse"]
        if len(args) > 0:
            try:
                days = int(args[0])
            except:
                pass
        if len(args) > 1:
            try:
                limit = int(args[1])
            except:
                pass
        captured_func = show_timeline
        captured_args = [days, limit, reverse]
    else:
        print("constellation - maps project connections")
        print()
        print("usage:")
        print("  constellation.py             # show graph")
        print("  constellation.py --projects  # list all projects")
        print("  constellation.py --connections # show thematic links")
        print("  constellation.py --references # find code cross-refs")
        print("  constellation.py --git       # git overview")
        print("  constellation.py --git-connections # commit cross-refs")
        print("  constellation.py --dot       # DOT format (graphviz)")
        print("  constellation.py --mermaid   # Mermaid format")
        print("  constellation.py --export dot [file]    # export DOT to file")
        print("  constellation.py --export mermaid [file] # export Mermaid to file")
        print("  constellation.py --suggest   # integration ideas")
        print("  constellation.py --check     # verify all projects")
        print("  constellation.py --live      # live updating display")
        print("  constellation.py --live <n>  # custom refresh interval")
        print("  constellation.py --top       # top 5 most active projects")
        print("  constellation.py --top <n>   # top N most active projects")
        print("  constellation.py --heatmap   # activity heatmap")
        print("  constellation.py --summary   # compact overview")
        print("  constellation.py --timeline  # chronological commit view")
        print("  constellation.py --timeline <days> [limit] # custom range")
        print("  constellation.py --timeline --reverse # oldest first")
        print("  constellation.py --output [file] # save output to file (combine with above)")
        print("  constellation.py --all       # everything")
        return

    # execute captured function with output handling
    if captured_func:
        if output_path:
            content = capture_output(captured_func, *captured_args)
            # strip ANSI codes for file output
            import re
            content = re.sub(r'\033\[[0-9;]*m', '', content)
            result = save_output(content, output_path)
            print(f"saved to: {result}")
        else:
            captured_func(*captured_args)


if __name__ == "__main__":
    main()
