"""Summarize GitLab inventories without emitting project identifiers."""
import csv
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path


def summarize(path):
    counts = Counter()
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        deep = "repo_MB" in fields
        size, lfs = ("repo_MB", "lfs_MB") if deep else ("repo_size_bytes", "lfs_objects_size_bytes")
        if len(set(fields)) != len(fields) or not {"archived", "empty_repo", size} <= set(fields):
            raise ValueError
        unit = 1 if deep else 1048576
        for row in reader:
            if None in row or None in row.values():
                raise ValueError
            counts["Projects"] += 1
            archived, empty = (row[k].strip().lower() for k in ("archived", "empty_repo"))
            if archived in ("true", "yes", "1"):
                counts["Archived"] += 1
            elif empty in ("true", "yes", "1"):
                counts["Empty (excluding archived)"] += 1
            elif archived in ("false", "no", "0") and empty in ("false", "no", "0"):
                counts["Active scope (nonempty, unarchived)"] += 1
            else:
                counts["Unconfirmed scope"] += 1
            for key, label, threshold in ((size, "Repository", 1024 * unit), (lfs, "LFS", 1)):
                value = row.get(key, "").strip()
                if not value.isascii() or not value.isdecimal() or (deep and int(value) == 0):
                    counts[label + " size unconfirmed"] += 1
                elif int(value) >= threshold:
                    counts[label + (" at least 1 GiB" if key == size else " data reported")] += 1
            if row.get("has_ci_file", "").lower() in ("yes", "true", "external"):
                counts["CI configuration reported"] += 1
            if row.get("has_submodules", "").lower() in ("yes", "true", "1"):
                counts["Submodules reported"] += 1
            if row.get("mrs_open", "").isdigit() and int(row["mrs_open"]) > 0:
                counts["Projects with open merge requests"] += 1
    if not counts:
        raise ValueError
    return counts


def report(counts):
    lines = ["## GitLab to GitHub migration readiness", "", "| Check | Projects |", "|---|---:|"]
    lines.extend(f"| {k} | {v} |" for k, v in counts.items())
    lines += ["", "Checks cover all rows and can overlap. Only observed counts are shown.",
              "Missing fields do not prove absence. Confirm unknown sizes before batching.",
              "", "1. Agree on the archive policy and verify empty projects.",
              "2. Test a representative repository and a large or LFS-heavy one.",
              "3. Compare branches, tags and LFS objects. Check CI dependencies and open reviews before cutover."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    try:
        path = Path(sys.argv[1]).resolve(strict=True)
        if os.getenv("GITHUB_ACTIONS") == "true":
            path.relative_to(Path(os.environ["GITHUB_WORKSPACE"]).resolve())
        if not path.is_file() or path.suffix.lower() != ".csv":
            raise ValueError
        result = report(summarize(path))
    except (OSError, ValueError, csv.Error, IndexError):
        sys.exit("Provide a nonempty UTF-8 inventory CSV with the documented headers.")
    print(result)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(result)
    if os.getenv("GITHUB_OUTPUT"):
        with tempfile.NamedTemporaryFile(
            mode="w", dir=os.environ["RUNNER_TEMP"], suffix=".md", delete=False, encoding="utf-8"
        ) as output:
            output.write(result)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as outputs:
            print(f"report={output.name}", file=outputs)
