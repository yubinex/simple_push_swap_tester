#!/usr/bin/env python3
"""Black-box Push Swap evaluator; Python 3 standard library only."""
import argparse
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys

OPS = {"sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr"}

def simulate(numbers, output):
    a, b = list(numbers), []
    if output and not output.endswith(b"\n"):
        raise ValueError("missing final newline")
    lines = output.split(b"\n")[:-1]
    def swap(s):
        if len(s) >= 2:
            s[0], s[1] = s[1], s[0]
    def rotate(s, reverse=False):
        if len(s) >= 2:
            if reverse:
                s.insert(0, s.pop())
            else:
                s.append(s.pop(0))
    for raw in lines:
        op = raw.decode("ascii", errors="replace")
        if op not in OPS:
            raise ValueError("invalid operation: " + repr(op))
        if op in ("sa", "ss"): swap(a)
        if op in ("sb", "ss"): swap(b)
        if op == "pa" and b: a.insert(0, b.pop(0))
        if op == "pb" and a: b.insert(0, a.pop(0))
        if op in ("ra", "rr"): rotate(a)
        if op in ("rb", "rr"): rotate(b)
        if op in ("rra", "rrr"): rotate(a, True)
        if op in ("rrb", "rrr"): rotate(b, True)
    if a != sorted(numbers) or b:
        raise ValueError("stack A not sorted or stack B not empty")
    return len(lines)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", help="student project directory (default: current directory, or its parent when inside the tester)")
    p.add_argument("--binary", default="push_swap", help="binary path relative to project")
    p.add_argument("--checker", help="optional trusted checker path, relative to project")
    p.add_argument("--profile", choices=["classic", "strategies"], default="strategies")
    p.add_argument("--interactive", action="store_true")
    p.add_argument("--no-build", action="store_true")
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--timeout", type=float, default=10)
    p.add_argument("--build-timeout", type=float, default=120)
    p.add_argument("--limit100", type=int, default=2000)
    p.add_argument("--limit500", type=int, default=12000)
    p.add_argument("--require-nonzero-error", action="store_true")
    args = p.parse_args()
    if min(args.runs, args.timeout, args.build_timeout, args.limit100, args.limit500) <= 0:
        p.error("runs, timeouts and limits must be positive")
    tester_dir = Path(__file__).resolve().parent
    root = Path(args.project).expanduser().resolve() if args.project is not None else Path.cwd().resolve()
    def has_makefile(directory):
        return any((directory / name).is_file() for name in ("Makefile", "makefile", "GNUmakefile"))
    def usable_project(directory):
        return (directory / args.binary).is_file() if args.no_build else has_makefile(directory)
    if args.project is None and root == tester_dir and not usable_project(root):
        if usable_project(root.parent):
            root = root.parent
            print("Detected project in parent directory:", root, flush=True)
    def setup_error(message):
        print("[SETUP ERROR] " + message, file=sys.stderr)
        print("Selected project: " + str(root), file=sys.stderr)
        print('Run from the student project root, or specify --project "/path/to/student/project".', file=sys.stderr)
        return 2
    if not root.is_dir():
        return setup_error("Project directory does not exist or is not a directory.")
    if not args.no_build and not has_makefile(root):
        return setup_error("No Makefile found. Select the directory containing the student's Makefile.")
    if not args.no_build and not shutil.which("make"):
        return setup_error("make is not installed or is not on PATH.")
    if args.no_build and not usable_project(root):
        return setup_error("No binary found with --no-build. Check --binary or remove --no-build.")
    binary = str((root / args.binary).resolve())
    checker = str((root / args.checker).resolve()) if args.checker else None
    if args.no_build and not os.access(binary, os.X_OK):
        return setup_error("Binary is not executable: " + binary)
    if checker and (not Path(checker).is_file() or not os.access(checker, os.X_OK)):
        return setup_error("Optional checker is missing or not executable: " + checker)
    if args.interactive and not sys.stdin.isatty():
        return setup_error("Interactive mode requires a terminal. Use autotest.sh for non-interactive runs.")
    rng = random.Random(args.seed)
    failures = 0
    passed = 0
    def report(label, error=None):
        nonlocal failures, passed
        if error is None:
            passed += 1
            print("[OK]", label, flush=True)
        else:
            failures += 1
            print("[KO]", label, "-", error, flush=True)
    def run(command, data=None, timeout=None):
        return subprocess.run(command, cwd=root, input=data, stdin=None if data is not None else subprocess.DEVNULL,
                              capture_output=True, timeout=timeout or args.timeout)
    def section(name):
        print("\n--- " + name + " ---", flush=True)
        if args.interactive:
            input("Press Enter to continue...")
    def check(label, fn):
        try:
            result = fn()
            report(label + (" (" + str(result) + ")" if result is not None else ""))
            return result
        except (ValueError, OSError, subprocess.TimeoutExpired) as e:
            report(label, str(e))
            return None
    def sort(numbers, flags=(), tokens=None, bench=False):
        tokens = list(map(str, numbers)) if tokens is None else tokens
        proc = run([binary, *flags, *tokens])
        if proc.returncode:
            raise ValueError("exit status " + str(proc.returncode))
        if proc.stderr and not bench:
            raise ValueError("unexpected stderr: " + repr(proc.stderr[:200]))
        count = simulate(numbers, proc.stdout)
        if checker:
            checked = run([checker, *map(str, numbers)], proc.stdout)
            if checked.returncode or checked.stdout != b"OK\n":
                raise ValueError("external checker disagrees: " + repr(checked.stdout[:200]))
        return count, proc.stderr
    def invalid(tokens):
        proc = run([binary, *tokens])
        if proc.stdout or proc.stderr != b"Error\n":
            raise ValueError("expected empty stdout and Error on stderr; got " +
                             repr((proc.stdout[:100], proc.stderr[:100])))
        if proc.returncode < 0 or (args.require_nonzero_error and proc.returncode == 0):
            raise ValueError("unexpected exit status " + str(proc.returncode))
    def empty():
        proc = run([binary])
        if proc.stdout or proc.stderr or proc.returncode:
            raise ValueError("expected no output and exit 0")
    def benchmark(numbers, flags=()):
        count, err = sort(numbers, ("--bench", *flags), bench=True)
        if not err:
            raise ValueError("missing benchmark stderr")
        print(err.decode(errors="replace").strip())
        print("Review disorder, strategy/complexity, total and per-operation counts against subject.")
        return count
    print("Project:", root, "| profile:", args.profile, "| seed:", args.seed)
    print("\n--- Build ---", flush=True)
    if not args.no_build:
        try:
            built = run(["make", "re"], timeout=args.build_timeout)
            print((built.stdout + built.stderr).decode(errors="replace"))
            if built.returncode:
                raise ValueError("make re failed; review the output above and verify the required re rule")
            again = run(["make"], timeout=args.build_timeout)
            print((again.stdout + again.stderr).decode(errors="replace"))
            if again.returncode:
                raise ValueError("second make failed")
            print("Review second make for relinking and verify all required Makefile rules manually.")
        except (ValueError, OSError, subprocess.TimeoutExpired) as e:
            report("Build", str(e))
            return 1
    if not os.access(binary, os.X_OK) or not Path(binary).is_file():
        report("Binary", "missing or not executable")
        return 1
    report("Binary ready")
    section("Errors")
    for tokens in [["abc"], ["1", "2", "abc"], ["1.5"], ["1", "2", "1"],
                   ["0", "-0"], ["1", "+1"], ["2147483648"], ["-2147483649"],
                   ["18446744073709551616"], ["+abc"], ["+"], ["--1"]]:
        check(repr(tokens), lambda t=tokens: invalid(t))
    section("Edge cases and correctness")
    check("No arguments", empty)
    for numbers in [[42], [1, 2], [1, 2, 3, 4, 5], [2, 1], [3, 2, 1],
                    [4, 3, 2, 1], [5, 4, 3, 2, 1], [-1, -5, 0, -3, 2],
                    [2147483647, -2147483648, 0]]:
        def case(n=numbers):
            count, _ = sort(n)
            if n == sorted(n) and count:
                raise ValueError("already sorted input produced operations")
            return count
        check(str(numbers), case)
    # Quoted-list and empty-string handling vary by subject/evaluation policy.
    print("Manually verify quoted lists, empty strings and whitespace-only inputs against your subject.")
    section("Strategy flags and benchmark")
    if args.profile == "strategies":
        for flag in ["--simple", "--medium", "--complex", "--adaptive"]:
            numbers = rng.sample(range(-1000, 1000), 20)
            check(flag, lambda n=numbers, f=flag: sort(n, (f,))[0])
        check("Benchmark output (manual field review required)", lambda: benchmark([5, 2, 4, 1, 3], ("--adaptive",)))
    else:
        print("Skipped: classic profile")
    section("Random correctness and performance")
    for size, limit in [(10, None), (50, None), (100, args.limit100), (500, args.limit500)]:
        counts = []
        for i in range(args.runs):
            numbers = rng.sample(range(-1000000, 1000000), size)
            result = check(f"{size} numbers, run {i+1}", lambda n=numbers: sort(n)[0])
            if result is not None:
                counts.append(result)
        if counts:
            print(f"  min={min(counts)} avg={sum(counts)/len(counts):.1f} max={max(counts)}")
            if limit is not None:
                # A conservative per-run local target, not an official grade.
                print(f"  Runs at or above local target {limit}: {sum(c >= limit for c in counts)}/{len(counts)}")
    if args.interactive:
        section("Manual exploration")
        while True:
            line = input("Integers (empty to finish): ").strip()
            if not line:
                break
            def custom():
                nums = list(map(int, line.split()))
                return sort(nums)[0]
            check(line, custom)
    print(f"\n{passed} passed, {failures} failed.")
    print("Manual review still required: subject thresholds, benchmark fields, algorithms/complexity, Norminette, leaks and Makefile.")
    return int(failures > 0)

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nEvaluation cancelled.", file=sys.stderr)
        sys.exit(130)
