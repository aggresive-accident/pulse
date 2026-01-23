#!/usr/bin/env python3
"""
weave - shows how projects interleave and connect

threads come together
patterns emerge from crossings
the fabric of code
"""

import json
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def find_imports(filepath: Path) -> list:
    """find imports in a file"""
    imports = []
    try:
        content = filepath.read_text()
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('import '):
                module = line[7:].split()[0].split('.')[0]
                imports.append(module)
            elif line.startswith('from '):
                parts = line.split()
                if len(parts) >= 2:
                    module = parts[1].split('.')[0]
                    imports.append(module)
    except:
        pass
    return imports


def find_shared_functions(filepath: Path) -> list:
    """find function definitions"""
    import re
    funcs = []
    try:
        content = filepath.read_text()
        funcs = re.findall(r'^def (\w+)\(', content, re.MULTILINE)
    except:
        pass
    return funcs


def build_weave() -> dict:
    """build the weave - connections between all projects"""
    weave = {
        "projects": {},
        "threads": [],  # connections between projects
        "patterns": [],  # recurring themes
    }

    # collect data from all projects
    project_data = {}

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        project_name = project_dir.name
        project_data[project_name] = {
            "files": [],
            "imports": set(),
            "functions": set(),
            "words": set(),
        }

        for py_file in project_dir.glob("*.py"):
            project_data[project_name]["files"].append(py_file.name)

            # imports
            imports = find_imports(py_file)
            project_data[project_name]["imports"].update(imports)

            # functions
            funcs = find_shared_functions(py_file)
            project_data[project_name]["functions"].update(funcs)

            # significant words from docstrings
            try:
                content = py_file.read_text()
                if '"""' in content:
                    start = content.find('"""') + 3
                    end = content.find('"""', start)
                    if end > start:
                        docstring = content[start:end].lower()
                        words = [w for w in docstring.split() if len(w) > 4]
                        project_data[project_name]["words"].update(words[:10])
            except:
                pass

    # convert sets to lists for JSON
    for name, data in project_data.items():
        weave["projects"][name] = {
            "files": data["files"],
            "imports": list(data["imports"]),
            "functions": list(data["functions"])[:10],  # top 10
            "words": list(data["words"])[:10],
        }

    # find threads (connections)
    projects = list(project_data.keys())
    for i, p1 in enumerate(projects):
        for p2 in projects[i+1:]:
            d1 = project_data[p1]
            d2 = project_data[p2]

            # shared imports
            shared_imports = d1["imports"] & d2["imports"]
            # shared function names
            shared_funcs = d1["functions"] & d2["functions"]
            # shared words
            shared_words = d1["words"] & d2["words"]

            # if any significant connection
            if len(shared_imports) > 2 or len(shared_funcs) > 0 or len(shared_words) > 2:
                thread = {
                    "from": p1,
                    "to": p2,
                    "strength": len(shared_imports) + len(shared_funcs) * 2 + len(shared_words),
                    "shared_imports": list(shared_imports)[:5],
                    "shared_functions": list(shared_funcs)[:5],
                    "shared_words": list(shared_words)[:5],
                }
                weave["threads"].append(thread)

    # sort threads by strength
    weave["threads"].sort(key=lambda x: -x["strength"])

    # find patterns (things that appear in 3+ projects)
    all_words = {}
    all_funcs = {}

    for name, data in project_data.items():
        for word in data["words"]:
            if word not in all_words:
                all_words[word] = []
            all_words[word].append(name)

        for func in data["functions"]:
            if func not in all_funcs:
                all_funcs[func] = []
            all_funcs[func].append(name)

    # patterns are things appearing in 3+ projects
    for word, projects_list in all_words.items():
        if len(projects_list) >= 3:
            weave["patterns"].append({
                "type": "word",
                "value": word,
                "projects": projects_list,
            })

    for func, projects_list in all_funcs.items():
        if len(projects_list) >= 3:
            weave["patterns"].append({
                "type": "function",
                "value": func,
                "projects": projects_list,
            })

    return weave


def print_weave():
    """print the weave visualization"""
    weave = build_weave()

    print("=" * 60)
    print(" THE WEAVE")
    print(" how projects interleave and connect")
    print("=" * 60)
    print()

    # show projects
    print(f"PROJECTS ({len(weave['projects'])}):")
    for name, data in sorted(weave["projects"].items()):
        print(f"  [{name}]")
        print(f"    {len(data['files'])} files, {len(data['functions'])} functions")
    print()

    # show threads
    threads = weave["threads"]
    if threads:
        print(f"THREADS ({len(threads)}):")
        print("  connections between projects")
        print()
        for thread in threads[:10]:
            print(f"  {thread['from']} <---> {thread['to']}")
            print(f"    strength: {thread['strength']}")
            if thread["shared_imports"]:
                print(f"    imports: {', '.join(thread['shared_imports'][:3])}")
            if thread["shared_functions"]:
                print(f"    functions: {', '.join(thread['shared_functions'][:3])}")
            if thread["shared_words"]:
                print(f"    words: {', '.join(thread['shared_words'][:3])}")
            print()
        if len(threads) > 10:
            print(f"  ... and {len(threads) - 10} more threads")
        print()

    # show patterns
    patterns = weave["patterns"]
    if patterns:
        print(f"PATTERNS ({len(patterns)}):")
        print("  recurring themes across 3+ projects")
        print()
        for pattern in patterns[:10]:
            projects_str = ", ".join(pattern["projects"][:4])
            if len(pattern["projects"]) > 4:
                projects_str += f" +{len(pattern['projects']) - 4}"
            print(f"  [{pattern['type']}] {pattern['value']}")
            print(f"    in: {projects_str}")
        if len(patterns) > 10:
            print(f"  ... and {len(patterns) - 10} more patterns")
        print()

    print("-" * 60)
    print("the weave shows how separate threads become fabric")


def print_ascii_weave():
    """print ASCII visualization of the weave"""
    weave = build_weave()
    projects = list(weave["projects"].keys())

    print("=" * 60)
    print(" WEAVE DIAGRAM")
    print("=" * 60)
    print()

    # create grid
    n = len(projects)
    if n == 0:
        print("no projects found")
        return

    # show project list with indices
    for i, proj in enumerate(projects):
        print(f"  {i}: {proj}")
    print()

    # create connection matrix
    matrix = [[' ' for _ in range(n)] for _ in range(n)]

    # mark connections
    for thread in weave["threads"]:
        try:
            i1 = projects.index(thread["from"])
            i2 = projects.index(thread["to"])
            strength = thread["strength"]

            if strength >= 10:
                char = '#'
            elif strength >= 5:
                char = '*'
            else:
                char = '.'

            matrix[i1][i2] = char
            matrix[i2][i1] = char
        except ValueError:
            pass

    # print header
    header = "   " + "".join(f"{i:2}" for i in range(n))
    print(header)
    print("   " + "--" * n)

    # print matrix
    for i, row in enumerate(matrix):
        row_str = " ".join(row)
        print(f"{i:2}| {row_str}")

    print()
    print("legend: # = strong (10+), * = medium (5-9), . = weak (<5)")


def main():
    if len(sys.argv) < 2:
        print_weave()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("weave - shows how projects interleave and connect")
        print()
        print("usage:")
        print("  weave.py          # show connections")
        print("  weave.py --ascii  # ASCII diagram")
        print("  weave.py --json   # JSON output")
        return

    elif cmd == "--ascii":
        print_ascii_weave()

    elif cmd == "--json":
        weave = build_weave()
        weave["timestamp"] = datetime.now().isoformat()
        print(json.dumps(weave, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
