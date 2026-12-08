# simple_push_swap_tester

Reusable black-box evaluator for 42 Push Swap. Requires Python 3 and, unless using --no-build, make. No external Python dependencies or checker required. Run untrusted student programs only in an appropriate isolated evaluation environment.

## Usage

Keep the tester separate from the student's repository:

```bash
git clone -b reusable-tester https://github.com/yubinex/simple_push_swap_tester.git
cd /path/to/student/project
bash /path/to/simple_push_swap_tester/walkthrough.sh
bash /path/to/simple_push_swap_tester/autotest.sh
```

Or invoke from anywhere with `--project /path/to/student/project`.
Both wrappers accept the same arguments; use `--help` for details.

- Default profile: strategies (newer subject with --simple, --medium, --complex, --adaptive and --bench).
- Older subject: add `--profile classic`.
- Optional independent cross-check: `--checker /path/to/trusted/checker_linux`.
- Reproducible random tests: `--seed 42 --runs 10`.
- Custom performance targets: `--limit100 700 --limit500 5500`. These are informational, not official grades.
- Existing binary: `--no-build`; alternative executable: `--binary path/to/push_swap`.
- Per-command timeout: `--timeout 10`; build timeout: `--build-timeout 120`.
- Require nonzero error exits only if mandated: `--require-nonzero-error`.

## Coverage and limitations

The built-in simulator validates every operation, final sorted stack A and empty stack B. Error output is checked separately on stdout and stderr. Random input includes negative values and fixed tests include integer limits. Reports individual correctness results and min/average/max operation counts.

The walkthrough pauses before each section and supports custom integer lists. Benchmark stderr is displayed for manual review rather than assuming exact field names. Check the official evaluation sheet for performance thresholds, benchmark formatting and values, algorithms, Makefile rules and relinking, quoted input policy, Norminette and memory leaks. The tester does not certify these requirements. A passing result is not a complete evaluation.

## Project detection and exit codes

Without `--project`, the current directory is used. If launched inside the tester repository and its parent contains a Makefile (or binary with `--no-build`), the parent is selected. Otherwise specify the exact student project path; no recursive search is performed. Setup failures exit 2, test/build failures exit 1, successful runs exit 0, and cancellation exits 130. Both wrappers check that Python 3 and the tester engine are available.
