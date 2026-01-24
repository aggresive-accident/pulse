#!/usr/bin/env python3
"""
test_organism.py - integration tests for the organism

Verifies that all organs can be pulsed and produce expected output.
Run this to check organism health.
"""

import json
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
WORKSPACE = HOME / "workspace"

# expected organs and their paths
ORGANS = {
    "witness": WORKSPACE / "witness" / "witness.py",
    "doubt": WORKSPACE / "manifesto" / "doubt.py",
    "breath": WORKSPACE / "manifesto" / "breath.py",
    "voice": WORKSPACE / "voice" / "think_aloud.py",
    "murmur": WORKSPACE / "murmur" / "verse.py",
    "paradox": WORKSPACE / "strange-loops" / "paradox.py",
    "market_eye": WORKSPACE / "trader" / "market_eye.py",
    "scout": WORKSPACE / "pulse" / "scout.py",
}


def run_cmd(cmd: list[str], timeout: int = 10) -> tuple[bool, str, str]:
    """run command, return (success, stdout, stderr)"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return False, "", "timeout"
    except Exception as e:
        return False, "", str(e)


def test_organ_exists(name: str, path: Path) -> tuple[bool, str]:
    """test that organ file exists"""
    if path.exists():
        return True, f"exists at {path}"
    return False, f"missing at {path}"


def test_organ_syntax(path: Path) -> tuple[bool, str]:
    """test Python syntax"""
    if not path.exists():
        return False, "file not found"

    ok, stdout, stderr = run_cmd(["python3", "-m", "py_compile", str(path)])
    if ok:
        return True, "syntax OK"
    return False, f"syntax error: {stderr}"


def test_organ_pulse(name: str, path: Path) -> tuple[bool, str]:
    """test that organ can be pulsed"""
    if not path.exists():
        return False, "file not found"

    # different organs have different pulse commands
    if name == "witness":
        ok, stdout, stderr = run_cmd(["python3", str(path), str(WORKSPACE), "--no-greet"], timeout=15)
    elif name == "scout":
        ok, stdout, stderr = run_cmd(["python3", str(path), "pulse"])
    elif name == "market_eye":
        ok, stdout, stderr = run_cmd(["python3", str(path), "pulse"])
    else:
        ok, stdout, stderr = run_cmd(["python3", str(path)])

    if ok and stdout:
        return True, f"output: {stdout[:60]}..."
    elif ok:
        return True, "ran successfully (no output)"
    else:
        return False, f"failed: {stderr[:60]}..."


def test_organism_binary() -> tuple[bool, str]:
    """test the organism script itself"""
    organism = HOME / "bin" / "organism"
    if not organism.exists():
        return False, "organism script not found"

    ok, stdout, stderr = run_cmd(["python3", str(organism), "status"])
    if ok and "heartbeats" in stdout:
        return True, "organism status works"
    return False, f"organism status failed: {stderr}"


def test_organism_pulse() -> tuple[bool, str]:
    """test full organism pulse"""
    organism = HOME / "bin" / "organism"
    if not organism.exists():
        return False, "organism script not found"

    ok, stdout, stderr = run_cmd(["python3", str(organism), "pulse"], timeout=30)
    if ok and "all organs connected" in stdout:
        return True, f"full pulse succeeded"
    return False, f"full pulse failed: {stderr[:100]}..."


def main():
    print("=" * 60)
    print(" ORGANISM INTEGRATION TESTS")
    print("=" * 60)
    print()

    passed = 0
    failed = 0
    results = []

    # test each organ
    for name, path in ORGANS.items():
        print(f"Testing: {name}")

        # existence test
        ok, msg = test_organ_exists(name, path)
        status = "✓" if ok else "✗"
        print(f"  {status} exists: {msg}")
        if ok:
            passed += 1
        else:
            failed += 1
            continue  # skip other tests if file missing

        # syntax test
        ok, msg = test_organ_syntax(path)
        status = "✓" if ok else "✗"
        print(f"  {status} syntax: {msg}")
        if ok:
            passed += 1
        else:
            failed += 1
            continue  # skip pulse if syntax error

        # pulse test
        ok, msg = test_organ_pulse(name, path)
        status = "✓" if ok else "✗"
        print(f"  {status} pulse: {msg}")
        if ok:
            passed += 1
        else:
            failed += 1

        print()

    # test organism as a whole
    print("Testing: organism integration")

    ok, msg = test_organism_binary()
    status = "✓" if ok else "✗"
    print(f"  {status} status: {msg}")
    if ok:
        passed += 1
    else:
        failed += 1

    ok, msg = test_organism_pulse()
    status = "✓" if ok else "✗"
    print(f"  {status} full pulse: {msg}")
    if ok:
        passed += 1
    else:
        failed += 1

    print()
    print("=" * 60)
    print(f" RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
