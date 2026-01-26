#!/usr/bin/env python3
"""
heartbeat - continuous pulse that logs to relay at intervals

a background process that:
- emits regular heartbeats
- logs status to relay
- proves the system is alive

the heartbeat is the proof of existence
"""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Singleton protection
sys.path.insert(0, str(Path.home() / "workspace" / "organism"))
try:
    from core.singleton import Singleton
    HAS_SINGLETON = True
except ImportError:
    HAS_SINGLETON = False

HOME = Path.home()
WORKSPACE = HOME / "workspace"
CHAIN_STATE = HOME / ".infinite-chain" / "state.json"
HEARTBEAT_LOG = HOME / ".heartbeat.log"


def get_chain_status() -> dict:
    """get current chain status"""
    if not CHAIN_STATE.exists():
        return {"iteration": 0, "streak": 0}

    try:
        state = json.loads(CHAIN_STATE.read_text())
        return {
            "iteration": state.get("iteration", 0),
            "streak": state.get("streak", {}).get("iterations", 0),
        }
    except:
        return {"iteration": 0, "streak": 0}


def get_file_count() -> int:
    """count python files in workspace"""
    count = 0
    for project in WORKSPACE.iterdir():
        if project.is_dir() and not project.name.startswith("."):
            count += len(list(project.glob("*.py")))
    return count


def log_heartbeat(message: str):
    """log a heartbeat to file"""
    timestamp = datetime.now().isoformat()
    with open(HEARTBEAT_LOG, "a") as f:
        f.write(f"{timestamp} - {message}\n")


def relay_message(message: str):
    """send message to relay"""
    relay_script = WORKSPACE / "relay" / "relay.py"
    if not relay_script.exists():
        return False

    try:
        subprocess.run(
            ["python3", str(relay_script), message],
            capture_output=True,
            timeout=5
        )
        return True
    except:
        return False


def generate_heartbeat_message() -> str:
    """generate a heartbeat message with status"""
    status = get_chain_status()
    file_count = get_file_count()
    timestamp = datetime.now().strftime("%H:%M:%S")

    messages = [
        f"heartbeat at {timestamp}: chain iteration {status['iteration']}, streak {status['streak']}",
        f"pulse at {timestamp}: {file_count} files alive, iteration {status['iteration']}",
        f"alive at {timestamp}: streak {status['streak']}, {file_count} programs",
        f"beat at {timestamp}: iteration {status['iteration']}, {file_count} files",
    ]

    import random
    return random.choice(messages)


def run_heartbeat(interval: float = 60.0, count: int = -1, relay: bool = False, verbose: bool = True):
    """run continuous heartbeat"""
    # Singleton protection - only one heartbeat can run
    guard = None
    if HAS_SINGLETON and count < 0:  # Only for continuous mode
        guard = Singleton("heartbeat")
        if not guard.acquire():
            print("heartbeat: already running (use 'singleton check heartbeat' to verify)")
            return

    if verbose:
        print(f"heartbeat started")
        print(f"  interval: {interval} seconds")
        print(f"  relay: {'yes' if relay else 'no'}")
        print(f"  count: {'infinite' if count < 0 else count}")
        if guard:
            print(f"  singleton: protected")
        print()
        print("press Ctrl+C to stop")
        print()

    beat_num = 0

    try:
        while count < 0 or beat_num < count:
            beat_num += 1
            message = generate_heartbeat_message()

            # log locally
            log_heartbeat(message)

            if verbose:
                print(f"[{beat_num}] {message}")

            # send to relay if enabled
            if relay:
                if relay_message(message):
                    if verbose:
                        print("      -> relayed")
                else:
                    if verbose:
                        print("      -> relay failed")

            # wait for next beat
            if count < 0 or beat_num < count:
                time.sleep(interval)

    except KeyboardInterrupt:
        print()
        print(f"heartbeat stopped after {beat_num} beats")
    finally:
        if guard:
            guard.release()


def show_log(last_n: int = 10):
    """show recent heartbeat log"""
    if not HEARTBEAT_LOG.exists():
        print("no heartbeat log found")
        return

    lines = HEARTBEAT_LOG.read_text().strip().split("\n")
    to_show = lines[-last_n:] if last_n > 0 else lines

    print(f"recent heartbeats ({len(to_show)} of {len(lines)}):")
    print()
    for line in to_show:
        print(f"  {line}")


def show_status():
    """show heartbeat status"""
    if not HEARTBEAT_LOG.exists():
        print("no heartbeat history")
        return

    lines = HEARTBEAT_LOG.read_text().strip().split("\n")

    if not lines:
        print("no heartbeats recorded")
        return

    total = len(lines)
    last_beat = lines[-1].split(" - ")[0] if lines else "unknown"
    first_beat = lines[0].split(" - ")[0] if lines else "unknown"

    print("heartbeat status:")
    print(f"  total beats: {total}")
    print(f"  first beat: {first_beat}")
    print(f"  last beat: {last_beat}")

    # calculate rate if enough data
    if len(lines) >= 2:
        try:
            first_time = datetime.fromisoformat(first_beat)
            last_time = datetime.fromisoformat(last_beat)
            duration = (last_time - first_time).total_seconds()
            if duration > 0:
                rate = total / duration * 60  # per minute
                print(f"  average rate: {rate:.2f} beats/minute")
        except:
            pass


def main():
    if len(sys.argv) < 2:
        print("heartbeat - continuous pulse that logs to relay")
        print()
        print("usage:")
        print("  heartbeat.py run [interval] [--relay]  # run heartbeat")
        print("  heartbeat.py once [--relay]            # single beat")
        print("  heartbeat.py log [N]                   # show log")
        print("  heartbeat.py status                    # show status")
        return

    cmd = sys.argv[1]

    if cmd == "run":
        interval = float(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else 60.0
        relay = "--relay" in sys.argv
        run_heartbeat(interval, relay=relay)

    elif cmd == "once":
        relay = "--relay" in sys.argv
        run_heartbeat(interval=0, count=1, relay=relay)

    elif cmd == "log":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        show_log(n)

    elif cmd == "status":
        show_status()

    else:
        print(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
