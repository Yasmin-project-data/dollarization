"""
Checks for the revision / endterm numbers.

1. Consistency: every number in model/endterm_artifact.json has a row in
   ledger/evidence_ledger.csv (source, script, file, where used) and vice versa.
2. Reproducibility: the numbers the pipeline just produced equal the numbers recorded in
   docs/expected_numbers_endterm.json, within the tolerance written next to each number.

    python src/check_endterm.py            compare
    python src/check_endterm.py --record   write the current numbers as the expected ones
                                           (only after a deliberate change; say so in the commit)

Tolerances: dollarization headline +-0.01 pp; other numbers as in TOLERANCES below.
Exit code is 1 if anything fails, so src/update.py stops.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ARTIFACT = Path("model/endterm_artifact.json")
LEDGER = Path("ledger/evidence_ledger.csv")
EXPECTED = Path("docs/expected_numbers_endterm.json")
DEFAULT_TOLERANCE = 0.01
TOLERANCES = {"dollarization_latest": 0.01, "dollarization_change": 0.01,
              "fx_best_other_ratio": 0.001, "nowcast_rmse_ratio": 0.001, "nowcast_dm_p": 0.01,
              "usd_kzt_last": 0.01, "breakeven_change": 0.01, "tenge_won_share": 0.5}


def load():
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    ledger = pd.read_csv(LEDGER)
    return artifact, ledger


def check_consistency(artifact, ledger):
    problems = []
    in_artifact, in_ledger = set(artifact["numbers"]), set(ledger["id"])
    for missing in sorted(in_artifact - in_ledger):
        problems.append(f"number '{missing}' has no row in the ledger")
    for extra in sorted(in_ledger - in_artifact):
        problems.append(f"ledger row '{extra}' is not in the artifact")
    for column in ("source", "script", "file", "where_used", "transformation"):
        empty = ledger[ledger[column].isna() | (ledger[column].astype(str).str.strip() == "")]
        for key in empty["id"]:
            problems.append(f"ledger row '{key}' has an empty '{column}'")
    for key, value in artifact["numbers"].items():
        if value is None:
            problems.append(f"number '{key}' is missing (NaN)")
    return problems


def compare_expected(artifact):
    if not EXPECTED.exists():
        return [f"FAIL  {EXPECTED} not found. After a deliberate change run: "
                "python src/check_endterm.py --record"], 1
    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))
    rows, failures = [], 0
    for key, item in expected.items():
        got = artifact["numbers"].get(key)
        want, tol = item["value"], item["tolerance"]
        if isinstance(want, str) or isinstance(got, str) or got is None:
            ok = got == want
            note = "(exact)"
        else:
            ok = abs(got - want) <= tol
            note = f"(+/-{tol})"
        failures += 0 if ok else 1
        rows.append(f"{'PASS' if ok else 'FAIL'}  {key:<28} expected {str(want):<14} got {str(got):<14} {note}")
    return rows, failures


def main(argv):
    artifact, ledger = load()
    if "--record" in argv:
        expected = {k: {"value": v, "tolerance": TOLERANCES.get(k, DEFAULT_TOLERANCE)}
                    for k, v in artifact["numbers"].items()}
        EXPECTED.write_text(json.dumps(expected, indent=1), encoding="utf-8")
        print(f"Recorded {len(expected)} expected numbers in {EXPECTED}")
        return 0
    problems = check_consistency(artifact, ledger)
    for problem in problems:
        print("FAIL  consistency:", problem)
    if not problems:
        print(f"PASS  consistency: {len(ledger)} numbers, each with a ledger row")
    rows, failures = compare_expected(artifact)
    print("\n".join(rows))
    if problems or failures:
        print(f"\n{len(problems)} consistency problem(s), {failures} number(s) outside tolerance.")
        return 1
    print(f"\nAll {len(rows)} recorded numbers reproduce within tolerance.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
