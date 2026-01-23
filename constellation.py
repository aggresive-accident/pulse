#!/usr/bin/env python3
"""
constellation - maps the connections between all projects

sees the projects as a network of related ideas
traces how they reference each other
shows the patterns that connect them
"""

import sys
import subprocess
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


def main():
    if len(sys.argv) < 2:
        print("constellation - the network of projects")
        print()
        show_graph()
        return

    cmd = sys.argv[1]

    if cmd == "--projects":
        show_projects()
    elif cmd == "--connections":
        show_connections()
    elif cmd == "--references":
        find_actual_references()
    elif cmd == "--graph":
        show_graph()
    elif cmd == "--suggest":
        suggest_integrations()
    elif cmd == "--check":
        run_cross_check()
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
        suggest_integrations()
    else:
        print("constellation - maps project connections")
        print()
        print("usage:")
        print("  constellation.py             # show graph")
        print("  constellation.py --projects  # list all projects")
        print("  constellation.py --connections # show thematic links")
        print("  constellation.py --references # find code cross-refs")
        print("  constellation.py --suggest   # integration ideas")
        print("  constellation.py --check     # verify all projects")
        print("  constellation.py --all       # everything")


if __name__ == "__main__":
    main()
