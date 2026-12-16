"""Smoke checks for deterministic simulator, forecast, audit filter and PDF."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

import pymupdf
from audit_view import filter_by_group
from incident_report import create_report
from predictive_demo import forecast_capacity
from simulator import SCENARIOS, run_simulation


def main():
    passed = 0
    total = 0
    forecast = forecast_capacity()
    total += 1
    passed += int(bool(forecast["days_to_90_interval"] and forecast["hypotheses"]
                       and forecast["cause"].startswith("Cause non établie")))
    for scenario_name in SCENARIOS:
        total += 1
        passed += int(run_simulation(scenario_name)["label"] == "SIMULÉ")
    sample_audit = [{"groups": ["technicien"]}, {"groups": ["responsable"]}]
    total += 2
    passed += int(len(filter_by_group(sample_audit, "technicien")) == 1)
    passed += int(len(filter_by_group(sample_audit, "Tous")) == 2)
    pdf = create_report({"question": "AL-01?", "answer": "Orange",
                         "citations": ["P05-TAB01-L01"]})
    with pymupdf.open(stream=pdf, filetype="pdf") as report:
        total += 2
        passed += int(len(report) == 1)
        passed += int("P05-TAB01-L01" in report[0].get_text())
    print(f"{passed}/{total} local feature checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
