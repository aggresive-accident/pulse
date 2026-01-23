#!/usr/bin/env python3
"""
ascii_tree - generates ASCII art from project structure

visualizes the directory structure
as art you can read

the shape of code
"""

import sys
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"

# tree drawing characters
BOX_BRANCH = "├── "
BOX_LAST = "└── "
BOX_PIPE = "│   "
BOX_SPACE = "    "


def tree_lines(path: Path, prefix: str = "", is_last: bool = True, depth: int = 0, max_depth: int = -1) -> list[str]:
    """generate tree lines for a path"""
    lines = []

    if max_depth >= 0 and depth > max_depth:
        return lines

    # determine connector
    if depth == 0:
        connector = ""
    elif is_last:
        connector = BOX_LAST
    else:
        connector = BOX_BRANCH

    # add this item
    if path.is_dir():
        lines.append(f"{prefix}{connector}{path.name}/")
    else:
        lines.append(f"{prefix}{connector}{path.name}")

    # if directory, recurse
    if path.is_dir():
        # get children, excluding hidden
        children = [c for c in sorted(path.iterdir())
                    if not c.name.startswith(".")]

        # sort: directories first, then files
        dirs = [c for c in children if c.is_dir()]
        files = [c for c in children if c.is_file()]
        children = dirs + files

        for i, child in enumerate(children):
            is_last_child = (i == len(children) - 1)

            if depth == 0:
                child_prefix = ""
            elif is_last:
                child_prefix = prefix + BOX_SPACE
            else:
                child_prefix = prefix + BOX_PIPE

            lines.extend(tree_lines(child, child_prefix, is_last_child, depth + 1, max_depth))

    return lines


def generate_tree(path: Path, max_depth: int = -1) -> str:
    """generate complete tree for a path"""
    lines = tree_lines(path, depth=0, max_depth=max_depth)
    return "\n".join(lines)


def generate_forest() -> str:
    """generate trees for all projects in workspace"""
    lines = []
    lines.append("=" * 50)
    lines.append(" WORKSPACE FOREST")
    lines.append("=" * 50)
    lines.append("")

    projects = sorted([p for p in WORKSPACE.iterdir()
                      if p.is_dir() and not p.name.startswith(".")])

    for i, project in enumerate(projects):
        tree = generate_tree(project, max_depth=2)
        lines.append(tree)
        if i < len(projects) - 1:
            lines.append("")

    return "\n".join(lines)


def generate_compact_forest() -> str:
    """generate compact view of all projects"""
    lines = []
    lines.append("workspace/")

    projects = sorted([p for p in WORKSPACE.iterdir()
                      if p.is_dir() and not p.name.startswith(".")])

    for i, project in enumerate(projects):
        is_last = (i == len(projects) - 1)
        connector = BOX_LAST if is_last else BOX_BRANCH

        # count files
        py_files = list(project.glob("*.py"))
        file_count = len(py_files)

        if file_count > 0:
            file_names = ", ".join(sorted([f.name for f in py_files[:3]]))
            if file_count > 3:
                file_names += f" +{file_count - 3}"
            lines.append(f"{connector}{project.name}/ ({file_count} .py: {file_names})")
        else:
            lines.append(f"{connector}{project.name}/")

    return "\n".join(lines)


def generate_stats_tree() -> str:
    """generate tree with statistics"""
    lines = []
    lines.append("workspace/")

    projects = sorted([p for p in WORKSPACE.iterdir()
                      if p.is_dir() and not p.name.startswith(".")])

    total_files = 0
    total_lines = 0

    for i, project in enumerate(projects):
        is_last = (i == len(projects) - 1)
        connector = BOX_LAST if is_last else BOX_BRANCH
        prefix = BOX_SPACE if is_last else BOX_PIPE

        py_files = list(project.glob("*.py"))
        file_count = len(py_files)
        total_files += file_count

        # count lines
        proj_lines = 0
        for f in py_files:
            try:
                proj_lines += len(f.read_text().split("\n"))
            except:
                pass
        total_lines += proj_lines

        lines.append(f"{connector}{project.name}/ [{file_count} files, {proj_lines} lines]")

        # show files
        for j, py_file in enumerate(sorted(py_files)):
            is_last_file = (j == len(py_files) - 1)
            file_connector = BOX_LAST if is_last_file else BOX_BRANCH

            try:
                file_lines = len(py_file.read_text().split("\n"))
                lines.append(f"{prefix}{file_connector}{py_file.name} ({file_lines})")
            except:
                lines.append(f"{prefix}{file_connector}{py_file.name}")

    lines.append("")
    lines.append(f"TOTAL: {len(projects)} projects, {total_files} files, {total_lines} lines")

    return "\n".join(lines)


def generate_visual_tree() -> str:
    """generate a more artistic visualization"""
    lines = []

    projects = sorted([p for p in WORKSPACE.iterdir()
                      if p.is_dir() and not p.name.startswith(".")])

    # calculate max files for scaling
    max_files = max(len(list(p.glob("*.py"))) for p in projects)

    lines.append("┌" + "─" * 48 + "┐")
    lines.append("│" + " WORKSPACE ".center(48) + "│")
    lines.append("├" + "─" * 48 + "┤")

    for project in projects:
        py_files = list(project.glob("*.py"))
        file_count = len(py_files)

        # create bar
        if max_files > 0:
            bar_width = int(file_count / max_files * 30)
        else:
            bar_width = 0
        bar = "█" * bar_width + "░" * (30 - bar_width)

        name = project.name[:12].ljust(12)
        count = str(file_count).rjust(2)

        lines.append(f"│ {name} {bar} {count} │")

    lines.append("└" + "─" * 48 + "┘")

    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print(generate_forest())
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("ascii_tree - generates ASCII art from project structure")
        print()
        print("usage:")
        print("  ascii_tree.py              # full forest view")
        print("  ascii_tree.py --compact    # compact view")
        print("  ascii_tree.py --stats      # tree with statistics")
        print("  ascii_tree.py --visual     # artistic bar chart")
        print("  ascii_tree.py --path <dir> # tree for specific directory")
        print("  ascii_tree.py --depth N    # limit depth")
        return

    elif cmd == "--compact":
        print(generate_compact_forest())

    elif cmd == "--stats":
        print(generate_stats_tree())

    elif cmd == "--visual":
        print(generate_visual_tree())

    elif cmd == "--path":
        path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
        depth = int(sys.argv[3]) if len(sys.argv) > 3 else -1
        if path.exists():
            print(generate_tree(path, max_depth=depth))
        else:
            print(f"path not found: {path}")

    elif cmd == "--depth":
        depth = int(sys.argv[2]) if len(sys.argv) > 2 else 2
        for project in sorted(WORKSPACE.iterdir()):
            if project.is_dir() and not project.name.startswith("."):
                print(generate_tree(project, max_depth=depth))
                print()

    else:
        # assume it's a path
        path = Path(cmd)
        if path.exists():
            print(generate_tree(path))
        else:
            print(f"unknown command or path: {cmd}")


if __name__ == "__main__":
    main()
