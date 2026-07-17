from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str]) -> int:
    print(f"$ {' '.join(command)}")
    completed = subprocess.run(command, cwd=ROOT, check=False)
    return completed.returncode


def guardrail_checks() -> int:
    """Run quick repository guardrail checks that are fast and deterministic.

    Currently checks that the copilot instructions declare the health invariant and that
    app/main.py implements the expected health response. Returns 0 on success, non-zero on failure.
    """
    instr = ROOT / ".github" / "copilot-instructions.md"
    if instr.exists():
        try:
            text = instr.read_text(encoding="utf8")
        except Exception:
            print("Unable to read .github/copilot-instructions.md")
            return 2
        if 'The `/health` endpoint MUST return JSON with exactly the shape' in text:
            # Verify the implementation in app/main.py contains the expected literal
            main_py = ROOT / "app" / "main.py"
            if not main_py.exists():
                print("app/main.py not found for guardrail check")
                return 2
            try:
                main_text = main_py.read_text(encoding="utf8")
            except Exception:
                print("Unable to read app/main.py for guardrail check")
                return 2
            # Look for the canonical return value
            if 'return {"status": "ok"}' not in main_text:
                print("Guardrail failure: /health does not return the required '{\"status\": \"ok\"}' payload.")
                print("Follow-up: restore the documented health response before merging.")
                return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run workshop validation checks.")
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Stop after the first test failure; intended for agent hooks.",
    )
    args = parser.parse_args()

    # Run guardrail checks first — they're fast and intended to catch deterministic policy violations.
    guard_code = guardrail_checks()
    if guard_code != 0:
        return guard_code

    test_command = [sys.executable, "-m", "pytest", "-q", "-m", "not lab1"]
    if args.fast:
        test_command.extend(["-x", "--maxfail=1"])

    commands = [
        [sys.executable, "-m", "ruff", "check", "app", "tests", "scripts"],
        test_command,
    ]
    for command in commands:
        return_code = run(command)
        if return_code != 0:
            return return_code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

