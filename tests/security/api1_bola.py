"""API1 – provjere vlasništva u Flaskovu testnom klijentu bez mrežnih poziva."""

from collections import Counter
from contextlib import closing
from datetime import datetime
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
REPORTS = ROOT / "docs" / "sigurnosni_izvjestaji"
ROLES = {"ana": "user", "ivo": "user", "lea": "vip_user", "tin": "admin"}
USERS = {name: i for i, name in enumerate(ROLES, start=1)}
NOTES = {name: 100 + uid for name, uid in USERS.items()}
NEW = {"title": "Novi naslov", "content": "Novi sadržaj"}
PAYLOAD = {"POST": NEW, "PUT": NEW, "PATCH": {"title": "Izmjena"}}
NOT_FOUND = {"error": "Bilješka nije pronađena."}


def cases():
    # Jedan slučaj = jedan zahtjev i nova baza. None označava zbirku bilješki.
    for actor, role in ROLES.items():
        yield "01", actor, "GET", None
        yield "02", actor, "GET", actor
        yield "03", actor, "POST", None
        yield "04", actor, "PUT", actor
        yield "05", actor, "PATCH", actor
        yield "06", actor, "DELETE", actor
        scenario = {"user": "07", "admin": "08", "vip_user": "09"}[role]
        for owner in USERS:
            if owner != actor:
                for method in ("GET", "PUT", "PATCH", "DELETE"):
                    yield scenario, actor, method, owner


def prepare_database(database):
    database.init_db()
    with closing(database.get_connection()) as db, db:
        for name, uid in USERS.items():
            db.execute(
                "INSERT INTO users (id, username, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                (uid, name, f"{name}@example.test", "unused", ROLES[name]),
            )
            db.execute(
                "INSERT INTO notes (id, user_id, title, content) VALUES (?, ?, ?, ?)",
                (NOTES[name], uid, f"Naslov {name}", f"Sadržaj {name}"),
            )


def snapshot(database):
    with closing(database.get_connection()) as db:
        return {row["id"]: dict(row) for row in db.execute("SELECT * FROM notes")}


class OwnershipTest(unittest.TestCase):
    def __init__(self, scenario, actor, method, owner):
        super().__init__()
        self.actor, self.method, self.owner = actor, method, owner
        self.foreign = owner is not None and owner != actor
        self.label = f"API1-{scenario}" + (" + 10" if self.foreign else "")
        self.path = "/notes" if owner is None else f"/notes/{NOTES[owner]}"
        self.expected = 404 if self.foreign else (201 if method == "POST" else 200)
        self.actual = "—"
        self.state = "NOT TESTED"
        self.step = "Priprema"

    def runTest(self):
        from app import app
        from auth import create_token
        from database import database

        # URL određuje samo simulirani zahtjev. Flask ne otvara mrežnu vezu.
        url = urlsplit(os.getenv("API_BASE_URL", "http://127.0.0.1:5000/api"))
        if url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
            raise ValueError("Neispravna adresa API-ja")
        if url.query or url.fragment or url.path.rstrip("/") != "/api":
            raise ValueError("Adresa mora završavati s /api")

        # Zatvori datoteku prije SQLitea i ukloni je čak i ako provjera padne.
        with NamedTemporaryFile(dir=ROOT / "tests", suffix=".db", delete=False) as file:
            path = Path(file.name)
        self.addCleanup(path.unlink, missing_ok=True)
        with (
            patch.object(database, "DB_PATH", path),
            patch.dict(app.config, TESTING=True, JWT_SECRET=secrets.token_hex(32)),
        ):
            prepare_database(database)
            before = snapshot(database)
            # Identitet izdaje sama aplikacija. Prijava je zasebna tema API2.
            with app.app_context():
                token = create_token(USERS[self.actor])
            self.step = "Izvođenje zahtjeva"
            response = app.test_client().open(
                "/api" + self.path, method=self.method, json=PAYLOAD.get(self.method),
                base_url=f"{url.scheme}://{url.netloc}",
                headers={"Authorization": f"Bearer {token}"},
            )
            self.actual = response.status_code
            self.step = "Stanje bilješki"
            after = snapshot(database)
            self.state = "FAIL"
            self.check_state(before, after)
            self.state = "PASS"
            self.step = "HTTP status"
            self.assertEqual(self.actual, self.expected)
            self.step = "JSON odgovor"
            self.assertTrue(response.is_json)
            body = response.get_json(silent=True)
            if self.foreign:
                self.assertEqual(body, NOT_FOUND)
            elif self.method == "POST":
                new_id = next(iter(after.keys() - before.keys()))
                self.assertEqual(body, after[new_id])
            elif self.method == "DELETE":
                self.assertEqual(body, {"message": "Bilješka je obrisana."})
            elif self.owner is None:
                self.assertEqual(body, [before[NOTES[self.actor]]])
            else:
                self.assertEqual(body, after[NOTES[self.actor]])
            self.step = "U redu"

    def check_state(self, before, after):
        if self.foreign or self.method == "GET":
            self.assertEqual(before, after)
            return

        # Provjeri i sve nepovezane zapise. Vrijeme izmjene određuje SQLite.
        own_id = NOTES[self.actor]
        if self.method == "POST":
            added = after.keys() - before.keys()
            self.assertEqual(len(added), 1)
            new_id = next(iter(added))
            self.assertEqual(after[new_id]["user_id"], USERS[self.actor])
            for field, value in NEW.items():
                self.assertEqual(after[new_id][field], value)
            self.assertEqual(before, {k: v for k, v in after.items() if k != new_id})
        elif self.method == "DELETE":
            self.assertEqual(after, {k: v for k, v in before.items() if k != own_id})
        else:
            self.assertIn(own_id, after)
            expected = before[own_id] | PAYLOAD[self.method]
            expected["updated_at"] = after[own_id]["updated_at"]
            self.assertEqual(after, before | {own_id: expected})


def revision():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "nepoznat"


def main():
    started = datetime.now().astimezone()
    counts = Counter()
    rows = []
    for case in cases():
        test = OwnershipTest(*case)
        result = test.run()
        if result.errors:
            status = "ERROR"
            # Ne upisuj sadržaj odgovora, tokene ni cijele iznimke u izvještaj.
            error = result.errors[0][1].strip().splitlines()[-1].split(":")[0]
            if not all(part.isidentifier() for part in error.split(".")):
                error = "Greška izvođenja"
            test.step += f" ({error})"
        elif result.failures:
            status = "FAIL"
        else:
            status = "PASS"
        counts[status] += 1
        rows.append(
            f"| {test.label} | {test.actor} ({ROLES[test.actor]}) | {test.owner or '—'} "
            f"| `{test.method} /api{test.path}` | {test.expected} | {test.actual} "
            f"| {test.state} | {test.step} | {status} |"
        )

    overall = "ERROR" if counts["ERROR"] else ("FAIL" if counts["FAIL"] else "PASS")
    summary = " · ".join(f"{key} {counts[key]}" for key in ("PASS", "FAIL", "ERROR", "N/A", "NOT TESTED"))
    lines = [
        "# SISNotes – API1:2023 Broken Object Level Authorization", "",
        f"- Pokretanje {started.isoformat(timespec='seconds')}",
        f"- Python {sys.version.split()[0]}, {sys.platform}, Flaskov testni klijent, privremeni SQLite",
        f"- Git HEAD `{revision()}` (moguće su lokalne izmjene)",
        f"- Broj slučajeva {len(rows)} · **{overall}**", f"- {summary}", "",
        "Svaki račun ima jednu bilješku. Popis mora sadržavati samo vlastitu bilješku. "
        "Za tuđu bilješku očekuje se 404 s porukom da nije pronađena. "
        "Oznaka + 10 znači da isti slučaj provjerava i očuvanost svih bilješki nakon odbijanja.", "",
        "Stanje označava podudaranje s očekivanim sadržajem baze nakon zahtjeva. "
        "Ishod uključuje i provjeru HTTP statusa i JSON odgovora.", "",
        "| Scenarij | Račun (uloga) | Vlasnik | Zahtjev | Očekivani HTTP | Stvarni HTTP | Stanje | Detalj | Ishod |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        *rows,
    ]
    REPORTS.mkdir(parents=True, exist_ok=True)
    report = REPORTS / f"API1_BOLA_{started:%Y%m%d_%H%M%S_%f_%z}.md"
    with report.open("x", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print(summary.replace(" · ", " | "))
    print(report)
    return 2 if counts["ERROR"] else int(bool(counts["FAIL"]))


if __name__ == "__main__":
    sys.exit(main())
