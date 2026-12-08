"""Pokreće regresijske testove SISNotes API-ja i sprema Markdown izvještaj."""

from contextlib import closing
from datetime import datetime
from html import escape
from pathlib import Path
import secrets
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import monotonic
import unittest
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "backend"))

USERS = [(1, "reg_user", "user"), (2, "reg_admin", "admin")]
NOTES = [
    (1, 1, "Bilješka korisnika", "Sadržaj korisnika"),
    (2, 2, "Bilješka administratora", "Sadržaj administratora"),
]
PASSWORD = "SISNotes-test-fixture"
NOT_FOUND = {"error": "Bilješka nije pronađena."}


def identity(user):
    return user["id"], user["username"], user["role"]


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # unittest može zabilježiti pogrešku pri uvozu aplikacije u izvještaj.
        import jwt
        from app import app
        from database import database
        from werkzeug.security import generate_password_hash

        cls.app, cls.database, cls.jwt = app, database, jwt
        cls.key = secrets.token_hex(32)
        cls.password_hash = generate_password_hash(PASSWORD)

    def setUp(self):
        self.checks = []
        folder = TemporaryDirectory(prefix="sisnotes-test-")
        self.addCleanup(folder.cleanup)
        db_path = patch.object(self.database, "DB_PATH", Path(folder.name) / "test.db")
        db_path.start()
        self.addCleanup(db_path.stop)
        config = patch.dict(self.app.config, TESTING=True, JWT_SECRET=self.key)
        config.start()
        self.addCleanup(config.stop)

        self.database.init_db()
        with closing(self.database.get_connection()) as db, db:
            db.executemany(
                "INSERT INTO users (id, username, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                [(uid, name, f"{name}@example.test", self.password_hash, role)
                 for uid, name, role in USERS],
            )
            db.executemany("INSERT INTO notes (id, user_id, title, content) VALUES (?, ?, ?, ?)", NOTES)
        self.client = self.app.test_client()

    def expect(self, label, expected, actual):
        self.checks.append((label, expected, actual))
        self.assertEqual(expected, actual, label)

    def request(self, method, path, status, *, token=None, data=None, expected_json=None):
        headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        response = self.client.open(path, method=method, headers=headers, json=data)
        actual = f"HTTP {response.status_code}, {response.mimetype}"
        self.expect(f"{method} {path}", f"HTTP {status}, application/json", actual)
        body = response.get_json()
        if expected_json is not None:
            self.expect(f"{method} {path} vraća {expected_json}", True, body == expected_json)
        return body

    def login(self, username):
        body = self.request("POST", "/api/login", 200, data={"username": username, "password": PASSWORD})
        token = body.get("token")
        self.expect(f"Izdan JWT za {username}", True, isinstance(token, str) and bool(token))
        return body

    def test_p0_dostupnost(self):
        """P0. Dostupnost API-ja"""
        self.request("GET", "/", 200, expected_json={"message": "SISProjekt pokrenut"})

    def test_s1_bez_tokena(self):
        """S1. Pristup bez JWT-a"""
        self.request("GET", "/api/notes", 401, expected_json={"error": "Potrebna je prijava."})

    def test_s2_nevaljan_token(self):
        """S2. Pristup s nevaljanim JWT-om"""
        self.request("GET", "/api/notes", 401, token="nevaljan-testni-token",
                     expected_json={"error": "Neispravan ili istekao token."})

    def test_s3_valjana_prijava(self):
        """S3. Prijava i pristup s izdanim JWT-om"""
        login = self.login("reg_user")
        self.expect("Identitet prijavljenog korisnika", USERS[0], identity(login["user"]))
        token = login["token"]
        claims = self.jwt.decode(token, self.key, algorithms=["HS256"], options={"require": ["sub", "exp"]})
        self.expect("JWT identifikator korisnika", "1", claims["sub"])
        notes = self.request("GET", "/api/notes", 200, token=token)
        self.expect("Vlasnici vraćenih bilješki", [1], [note["user_id"] for note in notes])

    def test_s4_zabrana_administracije(self):
        """S4. Zabrana pristupa administraciji običnom korisniku"""
        token = self.login("reg_user")["token"]
        self.request("GET", "/api/admin/users", 403, token=token,
                     expected_json={"error": "Potrebne su administratorske ovlasti."})

    def test_s5_administratorski_popis(self):
        """S5. Administratorski popis korisnika i dopuštena polja"""
        token = self.login("reg_admin")["token"]
        users = self.request("GET", "/api/admin/users", 200, token=token)
        fields = ["created_at", "email", "id", "role", "username"]
        self.expect("Polja svakog računa", [fields, fields], [sorted(user) for user in users])
        self.expect("Računi u popisu", USERS, [identity(user) for user in users])

    def test_s6_odvojeni_popisi(self):
        """S6. Odvajanje popisa bilješki po vlasniku"""
        for username, note_id, owner_id in (("reg_user", 1, 1), ("reg_admin", 2, 2)):
            token = self.login(username)["token"]
            notes = self.request("GET", "/api/notes", 200, token=token)
            self.expect(f"Parovi (bilješka, vlasnik) za {username}", [(note_id, owner_id)],
                        [(note["id"], note["user_id"]) for note in notes])

    def test_s7_pogresna_lozinka(self):
        """S7. Prijava s pogrešnom lozinkom"""
        self.request("POST", "/api/login", 401,
                     data={"username": "reg_user", "password": "pogresna-testna-lozinka"},
                     expected_json={"error": "Pogrešno korisničko ime ili lozinka."})

    def test_s8_tuda_biljeska(self):
        """S8. Pristup pojedinačnoj bilješci ograničen je na vlasnika"""
        token = self.login("reg_user")["token"]
        self.request("GET", "/api/notes/2", 404, token=token, expected_json=NOT_FOUND)
        self.request("PUT", "/api/notes/2", 404, token=token, expected_json=NOT_FOUND,
                     data={"title": "Novi naslov", "content": "Novi sadržaj"})
        self.request("PATCH", "/api/notes/2", 404, token=token, expected_json=NOT_FOUND,
                     data={"title": "Novi naslov"})
        self.request("DELETE", "/api/notes/2", 404, token=token, expected_json=NOT_FOUND)
        token = self.login("reg_admin")["token"]
        note = self.request("GET", "/api/notes/2", 200, token=token)
        self.expect("Naslov i sadržaj kod vlasnika", NOTES[1][2:], (note["title"], note["content"]))
        self.request("GET", "/api/notes/1", 404, token=token, expected_json=NOT_FOUND)

    def test_s9_vlastita_biljeska(self):
        """S9. Kreiranje, uređivanje i brisanje vlastite bilješke"""
        token = self.login("reg_user")["token"]
        note = self.request("POST", "/api/notes", 201, token=token,
                            data={"title": "Nova bilješka", "content": "Početni sadržaj"})
        self.expect("Vlasnik nove bilješke", 1, note["user_id"])
        path = f"/api/notes/{note['id']}"
        updated = {"title": "Novi naslov", "content": "Novi sadržaj"}
        partial = {"title": "Još noviji naslov"}
        patched = {**updated, **partial}
        steps = [("PUT", updated, updated), ("PATCH", partial, patched), ("GET", None, patched)]
        for method, data, expected in steps:
            body = self.request(method, path, 200, token=token, data=data)
            self.expect(f"Naslov i sadržaj · {method}", expected, {key: body[key] for key in expected})
        self.request("DELETE", path, 200, token=token, expected_json={"message": "Bilješka je obrisana."})
        self.request("GET", path, 404, token=token, expected_json=NOT_FOUND)


def markdown_row(*cells):
    values = []
    for cell in cells:
        if isinstance(cell, bool):
            cell = "da" if cell else "ne"
        values.append(escape(str(cell)).replace("|", "&#124;").replace("\n", " "))
    return "| " + " | ".join(values) + " |"


def write_report(tests, result, started, duration):
    lines = [
        "# SISNotes — izvještaj regresijskog testiranja", "",
        f"- Pokretanje: {started.isoformat(timespec='seconds')}",
        f"- Okruženje: `{Path(sys.prefix).name}`, Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}",
        f"- Trajanje: {duration:.2f} s",
        f"- Izvršeni scenariji: {result.testsRun}/{len(tests)}",
        f"- Padovi: {len(result.failures)} · Pogreške: {len(result.errors)}",
        f"- Ukupni ishod: **{'PROLAZ' if result.wasSuccessful() else 'PAD'}**", "",
        "| Scenarij | Provjera | Očekivano | Stvarno | Ishod |",
        "| --- | --- | --- | --- | --- |",
    ]
    for test in tests:
        for label, expected, actual in getattr(test, "checks", ()):
            outcome = "PROLAZ" if expected == actual else "PAD"
            lines.append(markdown_row(test.shortDescription(), label, expected, actual, outcome))
    for test, details in result.errors:
        error_type = details.strip().splitlines()[-1].partition(":")[0]
        lines.append(markdown_row(test.shortDescription() or str(test), "Izvršavanje testa",
                                  "Dovršeno", f"Pogreška ({error_type})", "POGREŠKA"))
    folder = PROJECT / "docs/regresijski_izvjestaji"
    folder.mkdir(parents=True, exist_ok=True)
    report = folder / f"SISNotes_regresija_{started:%Y%m%d_%H%M%S_%f_%z}.md"
    with report.open("x", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print(f"Markdown izvještaj: {report}")


if __name__ == "__main__":
    started, timer = datetime.now().astimezone(), monotonic()
    tests = list(unittest.defaultTestLoader.loadTestsFromTestCase(ApiTests))
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(tests))
    write_report(tests, result, started, monotonic() - timer)
    sys.exit(0 if result.wasSuccessful() else 1)
