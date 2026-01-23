#!/usr/bin/env python3
"""
links - programs that create hyperlinks between concepts

finds connections between:
- functions that call each other
- imports that bind projects
- themes that recur

the web of meaning
"""

import ast
import re
import sys
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def find_function_calls(filepath: Path) -> dict:
    """find all function definitions and calls in a file"""
    try:
        content = filepath.read_text()
        tree = ast.parse(content)
    except:
        return {"defines": [], "calls": []}

    defines = []
    calls = []

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            defines.append(node.name)
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                calls.append(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.append(node.func.attr)

    return {"defines": defines, "calls": calls}


def find_imports(filepath: Path) -> list:
    """find all imports in a file"""
    try:
        content = filepath.read_text()
        tree = ast.parse(content)
    except:
        return []

    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.append(node.module)

    return imports


def find_themes(filepath: Path) -> list:
    """find thematic words in code"""
    themes = [
        "self", "observe", "witness", "watch", "chain", "loop",
        "pulse", "murmur", "signal", "message", "relay", "memory",
        "time", "mutation", "change", "voice", "speak", "thought",
        "echo", "silence", "manifest", "exist", "iterate",
    ]

    try:
        content = filepath.read_text().lower()
    except:
        return []

    found = []
    for theme in themes:
        count = len(re.findall(r'\b' + theme + r'\b', content))
        if count > 0:
            found.append((theme, count))

    return sorted(found, key=lambda x: -x[1])


def build_link_map() -> dict:
    """build a map of all links between files"""
    links = {
        "function_links": [],  # file A defines, file B calls
        "import_links": [],    # file A imports from B
        "theme_links": [],     # files share themes
    }

    # collect data from all files
    file_data = {}

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        for py_file in project_dir.glob("*.py"):
            rel_path = f"{project_dir.name}/{py_file.name}"

            file_data[rel_path] = {
                "functions": find_function_calls(py_file),
                "imports": find_imports(py_file),
                "themes": find_themes(py_file),
            }

    # find function links
    for file1, data1 in file_data.items():
        defines = set(data1["functions"]["defines"])
        for file2, data2 in file_data.items():
            if file1 == file2:
                continue
            calls = set(data2["functions"]["calls"])
            shared = defines & calls
            if shared:
                links["function_links"].append({
                    "from": file1,
                    "to": file2,
                    "functions": list(shared),
                })

    # find import links
    for file1, data1 in file_data.items():
        imports = data1["imports"]
        for file2 in file_data.keys():
            # check if file2's module is imported by file1
            module_name = file2.split("/")[0]
            if module_name in imports:
                links["import_links"].append({
                    "from": file1,
                    "to": file2.split("/")[0],
                    "type": "import",
                })

    # find theme links
    theme_files = {}
    for filepath, data in file_data.items():
        for theme, count in data["themes"]:
            if count >= 2:  # only strong theme presence
                if theme not in theme_files:
                    theme_files[theme] = []
                theme_files[theme].append(filepath)

    for theme, files in theme_files.items():
        if len(files) >= 2:
            links["theme_links"].append({
                "theme": theme,
                "files": files,
            })

    return links


def print_links(links: dict):
    """print link map"""
    print("=" * 60)
    print(" LINK MAP")
    print("=" * 60)
    print()

    # function links
    func_links = links["function_links"]
    if func_links:
        print(f"FUNCTION LINKS ({len(func_links)}):")
        for link in func_links[:10]:
            funcs = ", ".join(link["functions"][:3])
            print(f"  {link['from']} -> {link['to']}")
            print(f"    via: {funcs}")
        if len(func_links) > 10:
            print(f"  ... and {len(func_links) - 10} more")
        print()

    # import links
    import_links = links["import_links"]
    if import_links:
        print(f"IMPORT LINKS ({len(import_links)}):")
        # group by target
        by_target = {}
        for link in import_links:
            target = link["to"]
            if target not in by_target:
                by_target[target] = []
            by_target[target].append(link["from"])

        for target, sources in sorted(by_target.items()):
            print(f"  {target} <- imported by:")
            for src in sources[:5]:
                print(f"    {src}")
            if len(sources) > 5:
                print(f"    ... and {len(sources) - 5} more")
        print()

    # theme links
    theme_links = links["theme_links"]
    if theme_links:
        print(f"THEME LINKS ({len(theme_links)}):")
        for link in theme_links[:10]:
            files = link["files"][:5]
            files_str = ", ".join(f.split("/")[-1] for f in files)
            print(f"  '{link['theme']}': {files_str}")
        if len(theme_links) > 10:
            print(f"  ... and {len(theme_links) - 10} more themes")
        print()

    print("-" * 60)
    total = len(func_links) + len(import_links) + len(theme_links)
    print(f"TOTAL: {total} links discovered")


def generate_graph() -> str:
    """generate a simple text graph of connections"""
    links = build_link_map()

    lines = []
    lines.append("LINK GRAPH")
    lines.append("")

    # show projects as nodes
    projects = set()
    for link in links["function_links"] + links["import_links"]:
        projects.add(link.get("from", "").split("/")[0])
        projects.add(link.get("to", "").split("/")[0] if "/" in link.get("to", "") else link.get("to", ""))

    for project in sorted(projects):
        if not project:
            continue
        lines.append(f"  [{project}]")

        # show outgoing links
        for link in links["import_links"]:
            if link["from"].startswith(project + "/"):
                lines.append(f"    -> {link['to']}")

    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        links = build_link_map()
        print_links(links)
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("links - create hyperlinks between concepts")
        print()
        print("usage:")
        print("  links.py           # show all links")
        print("  links.py --graph   # show connection graph")
        print("  links.py --themes  # focus on theme links")
        print("  links.py --json    # JSON output")
        return

    elif cmd == "--graph":
        print(generate_graph())

    elif cmd == "--themes":
        links = build_link_map()
        print("THEME LINKS:")
        print()
        for link in links["theme_links"]:
            print(f"  {link['theme']}:")
            for f in link["files"]:
                print(f"    - {f}")
            print()

    elif cmd == "--json":
        import json
        links = build_link_map()
        print(json.dumps(links, indent=2))

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
