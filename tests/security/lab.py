"""Zajednička priprema lokalnih testova i zapis rezultata bez sadržaja zahtjeva."""

from collections import Counter
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import os
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import NamedTemporaryFile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
REPORTS_ROOT = ROOT / "docs" / "python_testiranje" / "rezultati"
REPORTS = REPORTS_ROOT
run_id = os.getenv("SISNOTES_RUN_ID", "")
if run_id and run_id.replace("_", "").isalnum():
    REPORTS = REPORTS / run_id


# API7 i API10 dijele pregled iz docs/analiza_primjenjivosti_owasp.md.
# Sažetke ažurirati tek nakon ponovnog ručnog pregleda obiju kategorija.
REVIEWED_BACKEND = {
    "app.py": "2ef38bbeeb8bacaf0d858d973e77a5a4eb0b48cd35c56526225e82bcf8a8ad8a",
    "auth.py": "cc937f3501f8982d4e45b599b6f06a22da9c270c988ab62dec96307e027aef5b",
    "database/database.py": "93588588038ecb5ac60ae6358aa6d6cd6a6325c2805cb52df7e6360fc98546db",
    "database/seed.py": "094626696db76310808f0b8c0f7a6cc217cd944f7b122da9d24093e80e1d576d",
}


def check_applicability(name, title, reason):
    """Zadrži N/A samo dok se pregledani Python kod backenda ne promijeni."""
    category = name.split("_", 1)[0]
    label = f"{category} · Primjenjivost na Flask backend"
    heading = f"{category}:2023 {title}"
    backend = ROOT / "backend"
    # Čitanje teksta ujednačava prijelome redaka na Windowsu i Linuxu.
    current = {
        path.relative_to(backend).as_posix(): sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
        for path in backend.rglob("*.py")
    }
    if current != REVIEWED_BACKEND:
        return run(None, name, heading, pending=[(label, "Kod se razlikuje. Ponoviti pregled toka podataka.")])
    return run(None, name, heading, excluded=[(label, reason + " Pregledane Python datoteke su nepromijenjene.")])


class LocalTest(unittest.TestCase):
    def setUp(self):
        self.step, self.http = "Priprema", []
        from app import app
        from database import database

        url = urlsplit(os.getenv("API_BASE_URL", "http://127.0.0.1:5000/api"))
        if (url.scheme not in ("http", "https") or not url.hostname or url.username
                or url.password or url.query or url.fragment or url.path.rstrip("/") != "/api"):
            raise ValueError("Provjeri API_BASE_URL")
        self.origin = f"{url.scheme}://{url.netloc}"
        self.prefix = url.path.rstrip("/")

        # Svaki test dobiva vlastitu datoteku i vlastiti JWT ključ.
        with NamedTemporaryFile(dir=ROOT / "tests", suffix=".db", delete=False) as file:
            path = Path(file.name)
        self.addCleanup(path.unlink, missing_ok=True)
        self.enterContext(patch.object(database, "DB_PATH", path))
        self.enterContext(patch.dict(app.config, TESTING=True, JWT_SECRET=secrets.token_hex(32)))
        database.init_db()
        self.db = self.enterContext(closing(database.get_connection()))
        self.app = app
        self.client = app.test_client()

    def account(self, uid, role="user"):
        """Stvori lokalni račun i zatraži token od aplikacije bez provjere prijave."""
        from auth import create_token

        self.db.execute(
            "INSERT INTO users (id, username, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            (uid, f"test{uid}", f"test{uid}@example.test", "unused", role),
        )
        self.db.commit()
        with self.app.app_context():
            return create_token(uid)

    def raw(self, method, path, status, *, token=None, **options):
        headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        route = self.prefix + path
        self.step = f"{method} {route}"
        response = self.client.open(route, method=method, base_url=self.origin,
                                    headers=headers, **options)
        self.http.append(f"{method} {route} → {response.status_code}")
        if status is not None:
            self.assertEqual(response.status_code, status)
        return response

    def request(self, method, path, status, *, data=None, token=None):
        response = self.raw(method, path, status, token=token, json=data)
        self.step = "JSON odgovor"
        self.assertTrue(response.is_json)
        body = response.get_json(silent=True)
        self.assertIsNotNone(body)
        return body


class Result(unittest.TestResult):
    def addError(self, test, err):
        # U izvještaj spremi samo vrstu iznimke, bez osjetljivih vrijednosti.
        test.step += f" ({err[0].__name__})"
        super().addError(test, err)


def revision():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "nepoznat"


def versions():
    packages = []
    for package in ("Flask", "Werkzeug", "PyJWT"):
        try:
            packages.append(f"{package} {version(package)}")
        except PackageNotFoundError:
            packages.append(f"{package} nedostupan")
    return ", ".join(packages)


def run(test_class, name, title, *, pending=(), excluded=()):
    started = datetime.now().astimezone()
    rows = []
    counts = Counter()
    methods = unittest.defaultTestLoader.getTestCaseNames(test_class) if test_class else []
    for method in methods:
        test = test_class(method)
        test.step, test.http = "Priprema", []
        result = test.run(Result())
        if result.errors:
            status = "ERROR"
        elif result.failures:
            status = "FAIL"
        elif result.skipped:
            status = "NOT TESTED"
        else:
            status = "PASS"
        counts[status] += 1
        observed = "<br>".join(test.http) or "—"
        detail = "U redu" if status == "PASS" else test.step
        rows.append(f"| {test.shortDescription()} | {observed} | {detail} | {status} |")
    for label, reason in pending:
        rows.append(f"| {label} | — | {reason} | NOT TESTED |")
        counts["NOT TESTED"] += 1
    for label, reason in excluded:
        rows.append(f"| {label} | — | {reason} | N/A |")
        counts["N/A"] += 1

    summary = " · ".join(f"{key} {counts[key]}" for key in ("PASS", "FAIL", "ERROR", "N/A", "NOT TESTED"))
    lines = [
        f"# SISNotes – {title}", "",
        f"- Pokretanje {started.isoformat(timespec='seconds')}",
        f"- Python {sys.version.split()[0]}, {sys.platform}, {versions()}",
        "- Lokalna provjera s privremenom SQLite bazom" if test_class else "- Pregled primjenjivosti bez HTTP zahtjeva",
        f"- Git HEAD `{revision()}` (moguće su lokalne izmjene)",
        f"- {summary}", "",
        "| Scenarij i očekivanje | Opažanje | Detalj | Ishod |",
        "| --- | --- | --- | --- |", *rows,
    ]
    REPORTS.mkdir(parents=True, exist_ok=True)
    report = REPORTS / f"{name}_{started:%Y%m%d_%H%M%S_%f_%z}.md"
    with report.open("x", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print(summary.replace(" · ", " | "))
    print(report)
    return 2 if counts["ERROR"] else int(bool(counts["FAIL"]))
