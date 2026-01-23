#!/usr/bin/env python3
"""
bloom - watch how code grows over iterations

seeds become trees
ideas become programs
growth is exponential, then plateaus
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
CHAIN_STATE = HOME / ".infinite-chain" / "state.json"
BLOOM_HISTORY = HOME / ".bloom-history.json"


def count_current_state() -> dict:
    """count current code metrics"""
    state = {
        "timestamp": datetime.now().isoformat(),
        "projects": 0,
        "files": 0,
        "lines": 0,
        "functions": 0,
    }

    for project_dir in WORKSPACE.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith("."):
            continue

        state["projects"] += 1

        for py_file in project_dir.glob("*.py"):
            state["files"] += 1
            try:
                content = py_file.read_text()
                state["lines"] += len(content.split('\n'))
                state["functions"] += len(re.findall(r'^def \w+\(', content, re.MULTILINE))
            except:
                pass

    return state


def load_history() -> list:
    """load bloom history"""
    if BLOOM_HISTORY.exists():
        try:
            return json.loads(BLOOM_HISTORY.read_text())
        except:
            pass
    return []


def save_history(history: list):
    """save bloom history"""
    BLOOM_HISTORY.write_text(json.dumps(history, indent=2))


def record_bloom():
    """record current state to history"""
    history = load_history()
    state = count_current_state()

    # get current iteration from chain
    if CHAIN_STATE.exists():
        try:
            chain = json.loads(CHAIN_STATE.read_text())
            state["iteration"] = chain.get("iteration", len(history) + 1)
        except:
            state["iteration"] = len(history) + 1
    else:
        state["iteration"] = len(history) + 1

    history.append(state)
    save_history(history)

    return state


def print_bloom():
    """print bloom visualization"""
    history = load_history()

    print("=" * 60)
    print(" BLOOM - Code Growth Over Time")
    print("=" * 60)
    print()

    if not history:
        print("no history yet")
        print("run: bloom.py --record to start tracking")
        return

    # current state
    current = count_current_state()
    print("CURRENT STATE:")
    print(f"  {current['projects']} projects, {current['files']} files")
    print(f"  {current['lines']:,} lines, {current['functions']} functions")
    print()

    # growth chart
    print("GROWTH OVER TIME:")
    print()

    # find max for scaling
    max_lines = max(h["lines"] for h in history)
    max_files = max(h["files"] for h in history)

    for entry in history[-10:]:  # last 10 entries
        iter_num = entry.get("iteration", "?")
        lines = entry["lines"]
        files = entry["files"]

        # line bar
        line_bar_len = int((lines / max_lines) * 30) if max_lines > 0 else 0
        line_bar = "█" * line_bar_len

        print(f"  [{iter_num:3}] {lines:5} lines [{line_bar:30}]")

    print()

    # growth rate
    if len(history) >= 2:
        first = history[0]
        last = history[-1]

        lines_growth = last["lines"] - first["lines"]
        files_growth = last["files"] - first["files"]
        funcs_growth = last["functions"] - first["functions"]

        print("TOTAL GROWTH:")
        print(f"  lines: +{lines_growth:,} ({lines_growth / first['lines'] * 100:.1f}%)")
        print(f"  files: +{files_growth}")
        print(f"  functions: +{funcs_growth}")
        print()

        # average per iteration
        iterations = len(history)
        if iterations > 1:
            avg_lines = lines_growth / (iterations - 1)
            print(f"AVERAGE PER SNAPSHOT:")
            print(f"  ~{avg_lines:.1f} lines per recording")


def print_ascii_garden():
    """print ASCII art representation of growth"""
    history = load_history()

    print("=" * 60)
    print(" BLOOM GARDEN")
    print("=" * 60)
    print()

    if not history:
        print("  (empty garden)")
        print("  plant seeds with: bloom.py --record")
        return

    # represent growth as ASCII trees
    current = history[-1]
    files = current["files"]

    # tree representation
    tree_sizes = {
        "tiny": 5,
        "small": 15,
        "medium": 30,
        "large": 50,
        "huge": 100,
    }

    if files < 5:
        tree = "tiny"
    elif files < 15:
        tree = "small"
    elif files < 30:
        tree = "medium"
    elif files < 50:
        tree = "large"
    else:
        tree = "huge"

    trees = {
        "tiny": [
            "    *    ",
            "   /|\\   ",
            "    |    ",
        ],
        "small": [
            "     *     ",
            "    /|\\    ",
            "   / | \\   ",
            "     |     ",
        ],
        "medium": [
            "      *      ",
            "     /|\\     ",
            "    / | \\    ",
            "   /  |  \\   ",
            "      |      ",
            "     |||     ",
        ],
        "large": [
            "       *       ",
            "      /|\\      ",
            "     / | \\     ",
            "    /  |  \\    ",
            "   /   |   \\   ",
            "  /    |    \\  ",
            "       |       ",
            "      |||      ",
        ],
        "huge": [
            "        *        ",
            "       /|\\       ",
            "      / | \\      ",
            "     /  |  \\     ",
            "    /   |   \\    ",
            "   /    |    \\   ",
            "  /     |     \\  ",
            " /      |      \\ ",
            "        |        ",
            "       |||       ",
        ],
    }

    for line in trees[tree]:
        print("  " + line)

    print()
    print(f"  {files} files have bloomed")
    print(f"  {current['lines']:,} lines of growth")
    print(f"  iteration {current.get('iteration', '?')}")


def main():
    if len(sys.argv) < 2:
        print_bloom()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("bloom - watch how code grows over iterations")
        print()
        print("usage:")
        print("  bloom.py           # show growth")
        print("  bloom.py --record  # record current state")
        print("  bloom.py --garden  # ASCII garden")
        print("  bloom.py --json    # JSON output")
        print("  bloom.py --reset   # clear history")
        return

    elif cmd == "--record":
        state = record_bloom()
        print(f"recorded: iteration {state.get('iteration', '?')}")
        print(f"  {state['files']} files, {state['lines']:,} lines")

    elif cmd == "--garden":
        print_ascii_garden()

    elif cmd == "--json":
        history = load_history()
        current = count_current_state()
        output = {
            "timestamp": datetime.now().isoformat(),
            "current": current,
            "history": history,
        }
        print(json.dumps(output, indent=2))

    elif cmd == "--reset":
        if BLOOM_HISTORY.exists():
            BLOOM_HISTORY.unlink()
            print("history cleared")
        else:
            print("no history to clear")

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
