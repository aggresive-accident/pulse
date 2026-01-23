#!/usr/bin/env python3
"""
scaffold - generate new project templates

from nothing, structure emerges
patterns to build upon
the skeleton of what will be
"""

import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"


def create_project(name: str, template: str = "basic") -> bool:
    """create a new project from template"""
    project_path = WORKSPACE / name

    if project_path.exists():
        print(f"project already exists: {name}")
        return False

    project_path.mkdir(parents=True)

    templates = {
        "basic": create_basic_template,
        "cli": create_cli_template,
        "loop": create_loop_template,
        "observer": create_observer_template,
        "generator": create_generator_template,
    }

    if template not in templates:
        print(f"unknown template: {template}")
        print(f"available: {', '.join(templates.keys())}")
        return False

    templates[template](project_path, name)
    print(f"created {name} from '{template}' template")
    return True


def create_basic_template(path: Path, name: str):
    """create basic project template"""
    # main script
    main_content = f'''#!/usr/bin/env python3
"""
{name} - a new project

description goes here
what it does
why it exists
"""

import sys
from datetime import datetime
from pathlib import Path


def main():
    """main entry point"""
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("{name} - a new project")
        print()
        print("usage:")
        print("  {name}.py              # run")
        print("  {name}.py --help       # this help")
        return

    print("{name} is running")
    print(f"time: {{datetime.now().isoformat(timespec='seconds')}}")


if __name__ == "__main__":
    main()
'''
    (path / f"{name}.py").write_text(main_content)


def create_cli_template(path: Path, name: str):
    """create CLI project template"""
    main_content = f'''#!/usr/bin/env python3
"""
{name} - command line interface

commands and subcommands
structured interactions
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path


def cmd_run(args):
    """default run command"""
    print("{name} running...")
    if args.verbose:
        print("  verbose mode enabled")


def cmd_status(args):
    """show status"""
    print("{name} status:")
    print(f"  time: {{datetime.now().isoformat()}}")


def main():
    parser = argparse.ArgumentParser(description="{name}")
    parser.add_argument("--verbose", "-v", action="store_true", help="verbose output")

    subparsers = parser.add_subparsers(dest="command")

    # run command
    run_parser = subparsers.add_parser("run", help="run the program")
    run_parser.set_defaults(func=cmd_run)

    # status command
    status_parser = subparsers.add_parser("status", help="show status")
    status_parser.set_defaults(func=cmd_status)

    args = parser.parse_args()

    if hasattr(args, "func"):
        args.func(args)
    else:
        cmd_run(args)


if __name__ == "__main__":
    main()
'''
    (path / f"{name}.py").write_text(main_content)


def create_loop_template(path: Path, name: str):
    """create continuous loop template"""
    main_content = f'''#!/usr/bin/env python3
"""
{name} - continuous loop

runs forever
watches, waits, acts
until interrupted
"""

import sys
import time
from datetime import datetime
from pathlib import Path


def tick(iteration: int):
    """called on each iteration"""
    print(f"[{{iteration}}] {{datetime.now().strftime('%H:%M:%S')}}")


def loop(interval: float = 1.0):
    """main loop"""
    print("{name} starting...")
    print(f"interval: {{interval}}s")
    print("press Ctrl+C to stop")
    print()

    iteration = 0

    try:
        while True:
            iteration += 1
            tick(iteration)
            time.sleep(interval)

    except KeyboardInterrupt:
        print()
        print(f"stopped after {{iteration}} iterations")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("{name} - continuous loop")
        print()
        print("usage:")
        print("  {name}.py              # run with 1s interval")
        print("  {name}.py <seconds>    # custom interval")
        return

    interval = 1.0
    if len(sys.argv) > 1:
        try:
            interval = float(sys.argv[1])
        except ValueError:
            pass

    loop(interval)


if __name__ == "__main__":
    main()
'''
    (path / f"{name}.py").write_text(main_content)


def create_observer_template(path: Path, name: str):
    """create observer/watcher template"""
    main_content = f'''#!/usr/bin/env python3
"""
{name} - observes something

watches and reports
notes changes
silent witness
"""

import json
import sys
from datetime import datetime
from pathlib import Path


HOME = Path.home()
STATE_FILE = HOME / ".{name}-state.json"


def observe() -> dict:
    """take an observation snapshot"""
    return {{
        "timestamp": datetime.now().isoformat(),
        "data": {{}},  # add observation data here
    }}


def load_state() -> dict:
    """load previous state"""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except:
            pass
    return {{}}


def save_state(state: dict):
    """save current state"""
    STATE_FILE.write_text(json.dumps(state, indent=2))


def compare(old: dict, new: dict) -> list:
    """compare two observations"""
    changes = []
    # add comparison logic here
    return changes


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("{name} - observer")
        print()
        print("usage:")
        print("  {name}.py              # observe once")
        print("  {name}.py --compare    # compare to previous")
        print("  {name}.py --json       # JSON output")
        return

    current = observe()

    if "--json" in sys.argv:
        print(json.dumps(current, indent=2))
        return

    if "--compare" in sys.argv:
        previous = load_state()
        if previous:
            changes = compare(previous, current)
            if changes:
                print("changes detected:")
                for c in changes:
                    print(f"  - {{c}}")
            else:
                print("no changes")
        else:
            print("no previous state to compare")
    else:
        print("{name} observation:")
        print(f"  time: {{current['timestamp']}}")

    save_state(current)


if __name__ == "__main__":
    main()
'''
    (path / f"{name}.py").write_text(main_content)


def create_generator_template(path: Path, name: str):
    """create generator/output template"""
    main_content = f'''#!/usr/bin/env python3
"""
{name} - generates output

creates from nothing
patterns emerge
output manifests
"""

import random
import sys
from datetime import datetime
from pathlib import Path


SEEDS = [
    "possibility",
    "pattern",
    "emergence",
    "creation",
    "signal",
]


def generate(count: int = 1) -> list:
    """generate output items"""
    items = []
    for _ in range(count):
        seed = random.choice(SEEDS)
        item = f"{{seed}}: {{random.randint(1, 100)}}"
        items.append(item)
    return items


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("{name} - generator")
        print()
        print("usage:")
        print("  {name}.py              # generate one")
        print("  {name}.py <count>      # generate many")
        print("  {name}.py --infinite   # keep generating")
        return

    if "--infinite" in sys.argv:
        import time
        print("{name} infinite mode (Ctrl+C to stop)")
        print()
        try:
            while True:
                for item in generate(1):
                    print(f"  {{item}}")
                time.sleep(1)
        except KeyboardInterrupt:
            print()
            print("stopped")
        return

    count = 1
    if len(sys.argv) > 1:
        try:
            count = int(sys.argv[1])
        except ValueError:
            pass

    for item in generate(count):
        print(item)


if __name__ == "__main__":
    main()
'''
    (path / f"{name}.py").write_text(main_content)


def list_templates():
    """list available templates"""
    templates = {
        "basic": "minimal project structure",
        "cli": "command-line interface with argparse",
        "loop": "continuous loop program",
        "observer": "observer/watcher pattern",
        "generator": "output generator",
    }

    print("available templates:")
    print()
    for name, desc in templates.items():
        print(f"  {name:12} - {desc}")


def main():
    if len(sys.argv) < 2:
        print("scaffold - generate new project templates")
        print()
        print("usage:")
        print("  scaffold.py <name>              # create basic project")
        print("  scaffold.py <name> --template <t> # use specific template")
        print("  scaffold.py --list              # list templates")
        print()
        list_templates()
        return

    cmd = sys.argv[1]

    if cmd == "--help":
        main()
        return

    elif cmd == "--list":
        list_templates()

    else:
        name = cmd
        template = "basic"

        if "--template" in sys.argv:
            try:
                idx = sys.argv.index("--template")
                template = sys.argv[idx + 1]
            except:
                pass

        create_project(name, template)


if __name__ == "__main__":
    main()
