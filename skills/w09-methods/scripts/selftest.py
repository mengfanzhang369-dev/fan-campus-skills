#!/usr/bin/env python3
"""Self-test for check_completeness.py (synthetic cases only; no official score claimed)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_completeness import check  # noqa: E402

FULL = {
    "steps": [{"id": "st1", "source": "config.yaml L8"}],
    "settings": {"random_seed": 42, "source": "config.yaml"},
    "parameters": [{"name": "lr", "source": "config.yaml L12"}],
    "datasets": [{"name": "CIFAR-10", "source": "data.md L3"}],
    "baselines": [{"name": "ResNet-18", "version": "torchvision 0.15"}],
    "reproducibility": {"commands": ["python train.py"]},
    "limitations": [{"scope": "single GPU"}],
}

CASES = [
    ("full", FULL, True),
    ("missing_limitations", {k: v for k, v in FULL.items() if k != "limitations"}, False),
    ("param_no_source", {**FULL, "parameters": [{"name": "lr", "source": "MISSING"}]}, False),
    ("empty_datasets", {**FULL, "datasets": []}, False),
]


def main() -> int:
    results = []
    for name, data, expect_ok in CASES:
        rep = check(data)
        passed = rep["ok"] == expect_ok
        results.append({"case": name, "expected_ok": expect_ok,
                        "got_ok": rep["ok"], "pass": passed,
                        "detail": {k: rep[k] for k in
                                   ("missing_elements", "parameters_without_source")}})
    ok = all(r["pass"] for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": len(results),
                      "failed": [r["case"] for r in results if not r["pass"]],
                      "results": results,
                      "note": "synthetic regression only; no official score claimed"},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
