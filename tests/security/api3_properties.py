"""API3 – dopuštena polja pri pisanju i čitanju objekata."""

import sys

from lab import LocalTest, run


NOTE_FIELDS = {"id", "user_id", "title", "content", "created_at", "updated_at"}
ACCOUNT_FIELDS = {"id", "username", "email", "role", "created_at"}
NOTE = {"title": "Naslov", "content": "Primjer"}


class PropertyTests(LocalTest):
    def setUp(self):
        super().setUp()
        self.user = self.account(1)
        self.admin = self.account(2, "admin")

    def test_01_allowed_input(self):
        """API3-01 · Validator prihvaća samo naslov i sadržaj, uz djelomičnu izmjenu"""
        from app import valid_note

        self.step = "Dopuštena polja"
        self.assertTrue(valid_note(NOTE))
        for field in NOTE:
            self.assertTrue(valid_note({field: NOTE[field]}, partial=True))
            self.assertFalse(valid_note({field: NOTE[field]}))
        for field in sorted(NOTE_FIELDS - NOTE.keys()):
            self.step = f"Polje pod nadzorom poslužitelja ({field})"
            self.assertFalse(valid_note(NOTE | {field: 1}))
            self.assertFalse(valid_note(NOTE | {field: 1}, partial=True))

    def test_02_note_fields(self):
        """API3-02 · Spremanje 201, popis i detalji 200, točno šest polja bilješke"""
        note = self.request("POST", "/notes", 201, data=NOTE, token=self.user)
        self.assertEqual(set(note), NOTE_FIELDS)
        self.assertEqual(note["user_id"], 1)
        self.assertEqual(self.request("GET", "/notes", 200, token=self.user), [note])
        path = f"/notes/{note['id']}"
        self.assertEqual(self.request("GET", path, 200, token=self.user), note)
        for method, data in [("PUT", NOTE), ("PATCH", {"title": "Novi"})]:
            updated = self.request(method, path, 200, data=data, token=self.user)
            self.assertEqual(set(updated), NOTE_FIELDS)
            for key in ("id", "user_id", "created_at"):
                self.assertEqual(updated[key], note[key])

    def test_03_rejected_change(self):
        """API3-03 · Dodatno polje vraća 400 pri pisanju, baza ostaje nepromijenjena"""
        note = self.request("POST", "/notes", 201, data=NOTE, token=self.user)
        before = self.db.execute("SELECT * FROM notes").fetchall()
        for method in ("POST", "PUT", "PATCH"):
            path = "/notes" if method == "POST" else f"/notes/{note['id']}"
            data = {"title": "Promjena", "content": "Tekst", "extra": "test"}
            self.request(method, path, 400, data=data, token=self.user)
            self.step = "Očuvanost bilješki"
            self.assertEqual(self.db.execute("SELECT * FROM notes").fetchall(), before)

    def test_04_accounts(self):
        """API3-04 · Administratorski popis i detalji 200 s pet dopuštenih polja"""
        users = self.request("GET", "/admin/users", 200, token=self.admin)
        self.assertEqual(len(users), 2)
        for user in users:
            self.assertEqual(set(user), ACCOUNT_FIELDS)
            detail = self.request("GET", f"/admin/users/{user['id']}", 200, token=self.admin)
            self.assertEqual(detail, user)

    def test_05_login(self):
        """API3-05 · Prijava 200, odgovor sadrži samo token i tri polja identiteta"""
        import secrets
        from werkzeug.security import generate_password_hash

        password = secrets.token_hex(16)
        self.db.execute("UPDATE users SET password_hash=? WHERE id=1", (generate_password_hash(password),))
        self.db.commit()
        data = {"username": "test1", "password": password}
        body = self.request("POST", "/login", 200, data=data)
        self.assertEqual(set(body), {"token", "user"})
        self.assertEqual(body["user"], {"id": 1, "username": "test1", "role": "user"})


if __name__ == "__main__":
    sys.exit(run(PropertyTests, "API3_PROPERTIES", "API3:2023 Broken Object Property Level Authorization"))
