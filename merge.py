#!/usr/bin/env python3
"""
merge - merge outputs from multiple programs

combine voices into one
many streams, one river
unified output
"""

import json
import random
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def run_program(path: str, args: list = None) -> dict:
    """run a program and capture its output"""
    if args is None:
        args = []

    expanded_path = path.replace("~", str(HOME))

    try:
        cmd = ["python3", expanded_path] + args
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=15
        )
        return {
            "path": path,
            "args": args,
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except subprocess.TimeoutExpired:
        return {"path": path, "args": args, "success": False, "stdout": "", "stderr": "timeout"}
    except Exception as e:
        return {"path": path, "args": args, "success": False, "stdout": "", "stderr": str(e)}


def merge_sequential(programs: list) -> str:
    """merge outputs sequentially with separators"""
    lines = []
    lines.append("=" * 60)
    lines.append(" MERGED OUTPUT (Sequential)")
    lines.append("=" * 60)
    lines.append("")

    for prog in programs:
        result = run_program(prog["path"], prog.get("args", []))
        name = Path(prog["path"]).stem

        lines.append(f"--- {name} ---")
        if result["success"]:
            lines.append(result["stdout"].strip())
        else:
            lines.append(f"[error: {result['stderr'][:50]}]")
        lines.append("")

    return "\n".join(lines)


def merge_interleaved(programs: list) -> str:
    """merge outputs by interleaving lines"""
    lines = []
    lines.append("=" * 60)
    lines.append(" MERGED OUTPUT (Interleaved)")
    lines.append("=" * 60)
    lines.append("")

    # run all programs
    outputs = []
    for prog in programs:
        result = run_program(prog["path"], prog.get("args", []))
        name = Path(prog["path"]).stem
        if result["success"]:
            output_lines = result["stdout"].strip().split('\n')
        else:
            output_lines = [f"[{name} error]"]
        outputs.append({"name": name, "lines": output_lines})

    # interleave
    max_lines = max(len(o["lines"]) for o in outputs) if outputs else 0

    for i in range(max_lines):
        for output in outputs:
            if i < len(output["lines"]):
                line = output["lines"][i]
                if line.strip():
                    lines.append(f"[{output['name'][:6]:6}] {line}")

    return "\n".join(lines)


def merge_combined(programs: list) -> str:
    """merge all outputs into a single block"""
    lines = []
    lines.append("=" * 60)
    lines.append(" MERGED OUTPUT (Combined)")
    lines.append("=" * 60)
    lines.append("")

    all_content = []

    for prog in programs:
        result = run_program(prog["path"], prog.get("args", []))
        if result["success"]:
            all_content.append(result["stdout"].strip())

    # join all content
    lines.append("\n---\n".join(all_content))

    return "\n".join(lines)


def merge_weave(programs: list) -> str:
    """weave outputs by alternating one line from each program"""
    lines = []
    lines.append("=" * 60)
    lines.append(" MERGED OUTPUT (Weave)")
    lines.append("=" * 60)
    lines.append("")

    # run all programs
    outputs = []
    for prog in programs:
        result = run_program(prog["path"], prog.get("args", []))
        name = Path(prog["path"]).stem
        if result["success"]:
            output_lines = [l for l in result["stdout"].strip().split('\n') if l.strip()]
        else:
            output_lines = []
        outputs.append({"name": name, "lines": output_lines, "index": 0})

    # weave: take one line from each in round-robin
    active = [o for o in outputs if o["lines"]]
    while active:
        for output in active[:]:  # copy to allow modification
            if output["index"] < len(output["lines"]):
                line = output["lines"][output["index"]]
                lines.append(f"  {line}")
                output["index"] += 1
            else:
                active.remove(output)

    return "\n".join(lines)


def merge_shuffle(programs: list) -> str:
    """shuffle all output lines randomly"""
    lines = []
    lines.append("=" * 60)
    lines.append(" MERGED OUTPUT (Shuffle)")
    lines.append("=" * 60)
    lines.append("")

    # collect all lines
    all_lines = []
    for prog in programs:
        result = run_program(prog["path"], prog.get("args", []))
        name = Path(prog["path"]).stem
        if result["success"]:
            for line in result["stdout"].strip().split('\n'):
                if line.strip():
                    all_lines.append(f"  {line}")

    # shuffle
    random.shuffle(all_lines)

    lines.extend(all_lines)

    return "\n".join(lines)


# preset merges
PRESETS = {
    "wisdom": [
        {"path": "~/workspace/murmur/murmur.py", "args": ["3"]},
        {"path": "~/workspace/manifesto/manifesto.py", "args": ["--count", "3"]},
        {"path": "~/workspace/manifesto/fortune.py", "args": ["--count", "2"]},
    ],
    "status": [
        {"path": "~/workspace/pulse/health.py", "args": ["--quick"]},
        {"path": "~/workspace/pulse/synopsis.py", "args": ["--one"]},
    ],
    "reflect": [
        {"path": "~/workspace/selfsame/selfsame.py", "args": ["--json"]},
        {"path": "~/workspace/selfsame/diary.py", "args": ["--latest"]},
    ],
}


def print_preset(name: str, style: str = "sequential"):
    """print a preset merge"""
    if name not in PRESETS:
        print(f"unknown preset: {name}")
        print(f"available: {', '.join(PRESETS.keys())}")
        return

    programs = PRESETS[name]

    if style == "interleaved":
        print(merge_interleaved(programs))
    elif style == "combined":
        print(merge_combined(programs))
    elif style == "weave":
        print(merge_weave(programs))
    elif style == "shuffle":
        print(merge_shuffle(programs))
    else:
        print(merge_sequential(programs))


def main():
    if len(sys.argv) < 2:
        print("merge - merge outputs from multiple programs")
        print()
        print("presets:")
        for name, progs in PRESETS.items():
            paths = [Path(p["path"]).stem for p in progs]
            print(f"  {name}: {', '.join(paths)}")
        print()
        print("usage: merge.py <preset> [--interleaved|--combined]")
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("merge - merge outputs from multiple programs")
        print()
        print("usage:")
        print("  merge.py <preset>              # sequential merge")
        print("  merge.py <preset> --interleaved # interleave lines")
        print("  merge.py <preset> --combined   # single block")
        print("  merge.py <preset> --weave      # alternating lines")
        print("  merge.py <preset> --shuffle    # random order")
        print("  merge.py --json <preset>       # JSON output")
        print()
        print("presets:", ", ".join(PRESETS.keys()))
        return

    elif cmd == "--json":
        if len(sys.argv) < 3:
            print("need preset name")
            return

        preset = sys.argv[2]
        if preset not in PRESETS:
            print(f"unknown preset: {preset}")
            return

        programs = PRESETS[preset]
        results = []
        for prog in programs:
            result = run_program(prog["path"], prog.get("args", []))
            results.append(result)

        output = {
            "timestamp": datetime.now().isoformat(),
            "preset": preset,
            "results": results,
        }
        print(json.dumps(output, indent=2))

    elif cmd in PRESETS:
        style = "sequential"
        if "--interleaved" in sys.argv:
            style = "interleaved"
        elif "--combined" in sys.argv:
            style = "combined"
        elif "--weave" in sys.argv:
            style = "weave"
        elif "--shuffle" in sys.argv:
            style = "shuffle"
        print_preset(cmd, style)

    else:
        print(f"unknown command or preset: {cmd}")


if __name__ == "__main__":
    main()
