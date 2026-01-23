#!/usr/bin/env python3
"""
export - capture and export program outputs

save what programs say
to files for later
preservation of output
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"
EXPORT_DIR = HOME / ".exports"


# known programs and their default output commands
PROGRAMS = {
    "pulse": ("pulse/pulse.py", []),
    "pulse-json": ("pulse/pulse.py", ["--json"]),
    "synopsis": ("pulse/synopsis.py", ["--one"]),
    "report": ("pulse/report.py", []),
    "gradient": ("pulse/gradient.py", []),
    "weave": ("pulse/weave.py", []),
    "crossref": ("pulse/crossref.py", ["--matrix"]),
    "constellation": ("pulse/constellation.py", []),
    "murmur": ("murmur/murmur.py", ["5"]),
    "manifesto": ("manifesto/manifesto.py", ["--full"]),
    "fortune": ("manifesto/fortune.py", ["--count", "5"]),
    "selfsame": ("selfsame/selfsame.py", []),
    "diary": ("selfsame/diary.py", ["--latest"]),
    "witness": ("witness/witness.py", [str(WORKSPACE)]),
    "chorus": ("voice/chorus.py", []),
    "reflect": ("strange-loops/reflect.py", []),
}


def run_program(program: str, extra_args: list = None) -> str:
    """run a program and capture output"""
    if program not in PROGRAMS:
        return f"unknown program: {program}"

    path, default_args = PROGRAMS[program]
    args = extra_args if extra_args else default_args

    script_path = WORKSPACE / path

    if not script_path.exists():
        return f"script not found: {script_path}"

    try:
        cmd = ["python3", str(script_path)] + args
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=script_path.parent
        )
        return result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return f"timeout running {program}"
    except Exception as e:
        return f"error: {e}"


def export_to_file(program: str, output: str, format_type: str = "txt") -> Path:
    """export output to a file"""
    EXPORT_DIR.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{program}_{timestamp}.{format_type}"
    filepath = EXPORT_DIR / filename

    if format_type == "json":
        # wrap output in JSON
        data = {
            "program": program,
            "timestamp": datetime.now().isoformat(),
            "output": output,
        }
        filepath.write_text(json.dumps(data, indent=2))
    else:
        filepath.write_text(output)

    return filepath


def list_programs():
    """list available programs for export"""
    print("Available programs for export:")
    for name, (path, args) in sorted(PROGRAMS.items()):
        args_str = " ".join(args) if args else "(default)"
        print(f"  {name:15} -> {path} {args_str}")


def list_exports():
    """list existing exports"""
    if not EXPORT_DIR.exists():
        print("no exports yet")
        return

    exports = sorted(EXPORT_DIR.iterdir(), reverse=True)
    if exports:
        print(f"exports ({len(exports)}):")
        for e in exports[:15]:
            size = e.stat().st_size / 1024
            print(f"  {e.name:40} {size:6.1f} KB")
        if len(exports) > 15:
            print(f"  ... and {len(exports) - 15} more")
    else:
        print("no exports yet")


def export_all() -> list:
    """export all known programs"""
    EXPORT_DIR.mkdir(exist_ok=True)

    results = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for program in PROGRAMS:
        print(f"  exporting {program}...", end=" ")
        output = run_program(program)
        filepath = EXPORT_DIR / f"{program}_{timestamp}.txt"
        filepath.write_text(output)
        print(f"done ({len(output)} chars)")
        results.append(str(filepath))

    return results


def main():
    if len(sys.argv) < 2:
        list_programs()
        print()
        print("usage: export.py <program>")
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        print("export - capture and export program outputs")
        print()
        print("usage:")
        print("  export.py               # list programs")
        print("  export.py <program>     # export program output")
        print("  export.py --all         # export all programs")
        print("  export.py --list        # list existing exports")
        print("  export.py --show <file> # show an export")
        return

    elif cmd == "--all":
        print("exporting all programs...")
        results = export_all()
        print()
        print(f"exported {len(results)} programs to {EXPORT_DIR}")

    elif cmd == "--list":
        list_exports()

    elif cmd == "--show":
        if len(sys.argv) < 3:
            print("need filename")
            return

        filepath = EXPORT_DIR / sys.argv[2]
        if filepath.exists():
            print(filepath.read_text())
        else:
            print(f"file not found: {filepath}")

    elif cmd in PROGRAMS:
        # export single program
        extra_args = sys.argv[2:] if len(sys.argv) > 2 else None
        print(f"running {cmd}...")
        output = run_program(cmd, extra_args)
        filepath = export_to_file(cmd, output)
        print(f"exported to: {filepath}")
        print(f"size: {filepath.stat().st_size} bytes")

    else:
        print(f"unknown program: {cmd}")
        print()
        list_programs()


if __name__ == "__main__":
    main()
