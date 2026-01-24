#!/usr/bin/env python3
"""
test_organism.py - test the 7 organs (4 utility + 3 subagent)
"""

import subprocess
import sys
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"

# Utility organs (fast, local)
ORGANS = {
    "attention": WORKSPACE / "pulse" / "attention.py",
    "scout": WORKSPACE / "pulse" / "scout.py",
    "voice": WORKSPACE / "voice" / "think_aloud.py",
    "market_eye": WORKSPACE / "trader" / "market_eye.py",
}

# Subagent organs (dispatch Claude)
SUBAGENT_ORGANS = {
    "analyst": WORKSPACE / "organs" / "analyst.py",
    "researcher": WORKSPACE / "organs" / "researcher.py",
    "reviewer": WORKSPACE / "organs" / "reviewer.py",
    "implementer": WORKSPACE / "organs" / "implementer.py",
    "debugger": WORKSPACE / "organs" / "debugger.py",
}


def run(cmd, timeout=10):
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout.strip()
    except:
        return False, ""


def test_organ(name, path):
    """test one organ"""
    results = []

    # exists
    if path.exists():
        results.append(("exists", True))
    else:
        results.append(("exists", False))
        return results

    # syntax
    ok, _ = run(["python3", "-m", "py_compile", str(path)])
    results.append(("syntax", ok))

    # pulse - all organs with pulse command
    if name in ["attention", "scout", "market_eye", "analyst", "researcher", "reviewer", "implementer", "debugger"]:
        ok, output = run(["python3", str(path), "pulse"])
    else:
        ok, output = run(["python3", str(path)])
    results.append(("pulse", ok and len(output) > 0))

    return results


def main():
    print("organism tests")
    print()

    passed = 0
    failed = 0

    for name, path in ORGANS.items():
        print(f"[{name}]")
        for test, ok in test_organ(name, path):
            status = "✓" if ok else "✗"
            print(f"  {status} {test}")
            if ok:
                passed += 1
            else:
                failed += 1
        print()

    # test subagent organs (pulse only, no dispatch)
    print()
    for name, path in SUBAGENT_ORGANS.items():
        print(f"[{name}]")
        for test, ok in test_organ(name, path):
            status = "✓" if ok else "✗"
            print(f"  {status} {test}")
            if ok:
                passed += 1
            else:
                failed += 1
        print()

    # test organism pulse
    print("[organism]")
    ok, output = run([sys.executable, str(HOME / "bin" / "organism"), "pulse"], timeout=30)
    status = "✓" if ok else "✗"
    print(f"  {status} pulse")
    if ok:
        passed += 1
    else:
        failed += 1

    print()
    print(f"RESULTS: {passed} passed, {failed} failed")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
