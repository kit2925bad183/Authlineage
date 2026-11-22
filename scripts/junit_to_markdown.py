#!/usr/bin/env python3
"""Turn a pytest JUnit XML file into the Markdown test report required by Phase 5 (section 18).

Only executed tests appear; status comes from the XML (never typed by hand).
Usage: python scripts/junit_to_markdown.py junit.xml > docs/test_reports/<name>.md
"""
import sys
import xml.etree.ElementTree as ET


def main(path: str) -> int:
    root = ET.parse(path).getroot()
    suites = root.findall("testsuite") if root.tag == "testsuites" else [root]
    rows, total, failed = [], 0, 0
    for s in suites:
        for c in s.findall("testcase"):
            total += 1
            name = f"{c.get('classname')}::{c.get('name')}"
            doc = ""
            status, err = "PASS", ""
            for tag in ("failure", "error"):
                e = c.find(tag)
                if e is not None:
                    status, err = "FAIL", (e.get("message") or "").replace("|", "/")[:160]
                    failed += 1
            if c.find("skipped") is not None:
                status, err = "SKIPPED (not executed)", (c.find("skipped").get("message") or "")[:160]
            mod = c.get("classname").replace(".", "/") + ".py"
            rows.append(f"| `{name}` | {status} | {err or '—'} | `python -m pytest {mod}::{c.get('name')}` |")
    print(f"Executed: {total} tests; failed: {failed}. Source: `{path}` (pytest JUnit XML).\n")
    print("Expected result for every test = PASS (assertions are in the test code).\n")
    print("| Test | Actual | Error details | Reproduce |\n|---|---|---|---|")
    print("\n".join(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
