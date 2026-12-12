"""Pokreni API1–API10 redom i objedini izvještaje samo ovog pokretanja."""

from collections import Counter
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys

from lab import ROOT, revision, versions


SCRIPTS = [
    "api1_bola.py",
    "api2_auth.py",
    "api3_properties.py",
    "api4_resources.py",
    "api5_roles.py",
    "api6_flow.py",
    "api7_ssrf.py",
    "api8_config.py",
    "api9_inventory.py",
    "api10_unsafe_consumption.py",
]
STATUSES = ("PASS", "FAIL", "ERROR", "N/A", "NOT TESTED")


def report_counts(report):
    counts = Counter()
    for line in report.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            status = line.strip("| ").split("|")[-1].strip()
            if status in STATUSES:
                counts[status] += 1
    return counts


def main():
    start = datetime.now().astimezone()
    run_id = f"{sys.platform}_{start:%Y%m%d_%H%M%S_%f}"
    folder = ROOT / "docs" / "sigurnosni_izvjestaji" / run_id
    folder.mkdir(parents=True)
    lines = [
        "# SISNotes – OWASP API Security Top 10 (2023)", "",
        f"- Pokretanje {start.isoformat(timespec='seconds')}",
        f"- Python {sys.version.split()[0]}, {sys.platform}, {versions()}",
        f"- Git HEAD `{revision()}` (moguće su lokalne izmjene)", "",
        "Brojevi označavaju pojedinačne scenarije. N/A označava procjenu primjenjivosti. "
        "NOT TESTED uključuje otvorena pitanja i provjere okruženja. "
        "Rezultati vrijede za lokalne testove bez mrežnih poziva.", "",
        "| Izvještaj | PASS | FAIL | ERROR | N/A | NOT TESTED |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    totals = Counter()
    for number, script in enumerate(SCRIPTS, 1):
        print(f"API{number}", flush=True)
        # Svaka skripta ima vlastiti proces. FAIL ne prekida ostale kategorije.
        process = subprocess.run(
            [sys.executable, "-B", script], cwd=Path(__file__).resolve().parent,
            env=dict(os.environ, SISNOTES_RUN_ID=run_id),
        )
        reports = list(folder.glob(f"API{number}_*.md"))
        counts = report_counts(reports[0]) if len(reports) == 1 else Counter()
        if not counts:
            label = f"API{number} (nedostaje izvještaj)"
            counts["ERROR"] = 1
        else:
            label = f"[API{number}]({reports[0].name})"
            expected = 2 if counts["ERROR"] else int(bool(counts["FAIL"]))
            if process.returncode != expected:
                label += " (neočekivani izlazni kod)"
                counts["ERROR"] += 1
        totals.update(counts)
        lines.append(f"| {label} | " + " | ".join(str(counts[key]) for key in STATUSES) + " |")
    lines.append("| **Ukupno** | " + " | ".join(str(totals[key]) for key in STATUSES) + " |")
    summary = folder / "SAZETAK.md"
    summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(summary)
    return 2 if totals["ERROR"] else int(bool(totals["FAIL"]))


if __name__ == "__main__":
    sys.exit(main())
