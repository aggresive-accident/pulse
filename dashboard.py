#!/usr/bin/env python3
"""
dashboard - generates an HTML dashboard for pulse

creates a static HTML page showing:
- project stats
- code growth
- chain status
- constellation
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
OUTPUT_FILE = HOME / "outputs" / "dashboard.html"


def get_code_stats(filter_project: str = None) -> dict:
    """collect code statistics"""
    stats = {}
    total_lines = 0
    total_files = 0

    for project_path in sorted(WORKSPACE.iterdir()):
        if not project_path.is_dir():
            continue
        if project_path.name.startswith("."):
            continue
        if filter_project and project_path.name != filter_project:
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
            total_lines += lines
            total_files += len(py_files)

    stats["_total"] = {"lines": total_lines, "files": total_files}
    return stats


def get_chain_status() -> dict:
    """get infinite chain status"""
    state_file = HOME / ".infinite-chain" / "state.json"
    if not state_file.exists():
        return {}

    try:
        return json.loads(state_file.read_text())
    except:
        return {}


def get_git_status(filter_project: str = None) -> dict:
    """get git status for all projects"""
    statuses = {}

    for project_path in sorted(WORKSPACE.iterdir()):
        if not project_path.is_dir():
            continue
        if project_path.name.startswith("."):
            continue
        if filter_project and project_path.name != filter_project:
            continue
        if not (project_path / ".git").exists():
            continue

        try:
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                if result.stdout.strip():
                    statuses[project_path.name] = "dirty"
                else:
                    statuses[project_path.name] = "clean"
        except:
            statuses[project_path.name] = "error"

    return statuses


def generate_html(filter_project: str = None) -> str:
    """generate the dashboard HTML"""
    code_stats = get_code_stats(filter_project)
    chain_status = get_chain_status()
    git_status = get_git_status(filter_project)

    timestamp = datetime.now().isoformat(timespec="seconds")
    project_title = f" - {filter_project}" if filter_project else ""

    # build HTML
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>pulse dashboard{project_title}</title>
    <style>
        body {{
            font-family: monospace;
            background: #1a1a2e;
            color: #eee;
            padding: 20px;
            max-width: 900px;
            margin: 0 auto;
        }}
        h1, h2 {{
            color: #00ff88;
        }}
        .section {{
            background: #16213e;
            padding: 15px;
            margin: 15px 0;
            border-radius: 5px;
            border-left: 3px solid #00ff88;
        }}
        .stat {{
            display: inline-block;
            margin: 5px 15px 5px 0;
            padding: 5px 10px;
            background: #0f3460;
            border-radius: 3px;
        }}
        .stat-value {{
            color: #00ff88;
            font-size: 1.2em;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th, td {{
            text-align: left;
            padding: 8px;
            border-bottom: 1px solid #333;
        }}
        th {{
            color: #00ff88;
        }}
        .clean {{ color: #00ff88; }}
        .dirty {{ color: #ff6b6b; }}
        .footer {{
            margin-top: 30px;
            color: #666;
            font-size: 0.8em;
        }}
    </style>
</head>
<body>
    <h1>pulse dashboard{project_title}</h1>
    <p>generated: {timestamp}</p>

    <div class="section">
        <h2>chain status</h2>
        <div class="stat">iteration <span class="stat-value">{chain_status.get('iteration', 0)}</span></div>
        <div class="stat">streak <span class="stat-value">{chain_status.get('streak', {}).get('iterations', 0)}</span></div>
        <div class="stat">completed <span class="stat-value">{len(chain_status.get('completed', []))}</span></div>
        <div class="stat">ideas <span class="stat-value">{len(chain_status.get('ideas', []))}</span></div>
    </div>

    <div class="section">
        <h2>code statistics</h2>
        <table>
            <tr><th>project</th><th>lines</th><th>files</th><th>git</th></tr>
"""

    for name, stats in code_stats.items():
        if name == "_total":
            continue
        git_class = git_status.get(name, "unknown")
        git_display = "✓" if git_class == "clean" else "✗" if git_class == "dirty" else "?"
        html += f"""            <tr>
                <td>{name}</td>
                <td>{stats['lines']}</td>
                <td>{stats['files']}</td>
                <td class="{git_class}">{git_display}</td>
            </tr>
"""

    total = code_stats.get("_total", {"lines": 0, "files": 0})
    html += f"""            <tr>
                <th>total</th>
                <th>{total['lines']}</th>
                <th>{total['files']}</th>
                <th></th>
            </tr>
        </table>
    </div>

    <div class="section">
        <h2>recent completions</h2>
        <ul>
"""

    for task in chain_status.get("completed", [])[-5:]:
        if isinstance(task, dict):
            desc = task.get("description", "unknown")[:50]
        else:
            desc = str(task)[:50]
        html += f"            <li>{desc}</li>\n"

    html += """        </ul>
    </div>

    <div class="section">
        <h2>constellation</h2>
        <pre>
             murmur
            /      \\
           /        \\
     selfsame ------- manifesto
       |    \\       /    |
       |     \\     /     |
       |      pulse      |
       |     /     \\     |
       |    /       \\    |
     witness         strange-loops
           \\        /
            \\      /
             relay
        </pre>
    </div>

    <div class="footer">
        <p>pulse dashboard - auto-generated by dashboard.py</p>
        <p>refresh by running: python3 ~/workspace/pulse/dashboard.py</p>
    </div>
</body>
</html>
"""

    return html


def print_compact():
    """print a compact text-based dashboard"""
    code_stats = get_code_stats()
    chain_status = get_chain_status()
    git_status = get_git_status()

    total = code_stats.get("_total", {})
    iteration = chain_status.get("iteration", 0)
    streak = chain_status.get("streak", {}).get("iterations", 0)
    ideas = len(chain_status.get("ideas", []))
    completed = len(chain_status.get("completed", []))

    clean = sum(1 for s in git_status.values() if s == "clean")
    dirty = sum(1 for s in git_status.values() if s == "dirty")

    # one-line summary
    print(f"PULSE | iter:{iteration} streak:{streak} | {total.get('files', 0)} files {total.get('lines', 0)} lines | {clean}✓ {dirty}* | {ideas} ideas {completed} done")


def print_compact_detailed():
    """print a more detailed compact dashboard"""
    code_stats = get_code_stats()
    chain_status = get_chain_status()
    git_status = get_git_status()

    total = code_stats.get("_total", {})

    print("┌─ PULSE COMPACT ─────────────────────────────┐")

    # chain
    iteration = chain_status.get("iteration", 0)
    streak = chain_status.get("streak", {}).get("iterations", 0)
    ideas = len(chain_status.get("ideas", []))
    print(f"│ chain: iter {iteration}, streak {streak}, {ideas} ideas")

    # totals
    print(f"│ code:  {total.get('files', 0)} files, {total.get('lines', 0)} lines")

    # projects (compact)
    projects = [k for k in code_stats.keys() if not k.startswith("_")]
    print(f"│ projects: {', '.join(projects)}")

    # git status counts
    clean = sum(1 for s in git_status.values() if s == "clean")
    dirty = sum(1 for s in git_status.values() if s == "dirty")
    dirty_names = [k for k, v in git_status.items() if v == "dirty"]

    print(f"│ git: {clean} clean, {dirty} dirty")
    if dirty_names:
        print(f"│   dirty: {', '.join(dirty_names)}")

    print("└──────────────────────────────────────────────┘")


def main():
    # parse --project flag
    filter_project = None
    args = sys.argv[1:]
    if "--project" in args:
        idx = args.index("--project")
        if idx + 1 < len(args):
            filter_project = args[idx + 1]
            args = args[:idx] + args[idx+2:]
        else:
            print("--project requires a project name")
            return

    if len(args) > 0:
        cmd = args[0]

        if cmd == "--help":
            print("dashboard - generates pulse dashboard")
            print()
            print("usage:")
            print("  dashboard.py           # generate HTML dashboard")
            print("  dashboard.py --project <name> # filter to single project")
            print("  dashboard.py --compact # one-line text summary")
            print("  dashboard.py --compact-detailed # text dashboard")
            return

        elif cmd == "--compact":
            print_compact()
            return

        elif cmd == "--compact-detailed":
            print_compact_detailed()
            return

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    # set output filename based on filter
    if filter_project:
        output_path = OUTPUT_FILE.parent / f"dashboard-{filter_project}.html"
    else:
        output_path = OUTPUT_FILE

    html = generate_html(filter_project)
    output_path.write_text(html)

    print(f"dashboard generated: {output_path}")
    if filter_project:
        print(f"filtered to project: {filter_project}")
    print(f"open with: xdg-open {output_path}")


if __name__ == "__main__":
    main()
