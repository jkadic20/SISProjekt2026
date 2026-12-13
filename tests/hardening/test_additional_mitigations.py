"""Dodatne provjere za D-01 i D-02, odvojene od izvornog OWASP skupa."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "security"))
from lab import LocalTest, run


class AdditionalMitigationTests(LocalTest):
    def test_jwt_revocation(self):
        """D-01 · Odjava odmah opoziva samo trenutačni JWT."""
        from auth import create_token
        from database import database
        import jwt

        token = self.account(1)
        with self.app.app_context():
            other_token = create_token(1)
        self.assertNotEqual(token, other_token)
        self.request("GET", "/notes", 200, token=token)
        self.request("POST", "/logout", 200, token=token)
        self.request("GET", "/notes", 401, token=token)
        self.request("GET", "/notes", 200, token=other_token)

        # Opoziv se čuva u bazi i nakon ponovne inicijalizacije sheme.
        database.init_db()
        self.request("GET", "/notes", 401, token=token)
        claims = jwt.decode(token, self.app.config["JWT_SECRET"], algorithms=["HS256"])
        row = self.db.execute(
            "SELECT expires_at FROM revoked_tokens WHERE jti = ?", (claims["jti"],)
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["expires_at"], claims["exp"])

    def test_note_quota(self):
        """D-02 · Najviše 100 bilješki po korisniku; brisanje oslobađa mjesto."""
        token = self.account(1)
        other_token = self.account(2)
        self.assertEqual(self.app.config["MAX_NOTES_PER_USER"], 100)
        self.db.executemany(
            "INSERT INTO notes (user_id, title, content) VALUES (1, ?, ?)",
            [("Naslov", "Sadržaj")] * 99,
        )
        self.db.commit()
        note = {"title": "Nova bilješka", "content": "Sadržaj"}
        created = self.request("POST", "/notes", 201, token=token, data=note)
        self.request("POST", "/notes", 409, token=token, data=note)
        self.assertEqual(len(self.request("GET", "/notes", 200, token=token)), 100)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM notes WHERE user_id = 1"
        ).fetchone()[0], 100)

        # Kvote su neovisne, a uređivanje i brisanje ostaju dostupni.
        self.request("POST", "/notes", 201, token=other_token, data=note)
        self.request("PATCH", f"/notes/{created['id']}", 200, token=token,
                     data={"title": "Izmjena"})
        self.request("DELETE", f"/notes/{created['id']}", 200, token=token)
        self.request("POST", "/notes", 201, token=token, data=note)
        self.assertEqual(len(self.request("GET", "/notes", 200, token=token)), 100)


if __name__ == "__main__":
    sys.exit(run(AdditionalMitigationTests, "ADDITIONAL_MITIGATIONS",
                 "Dodatne sigurnosne mitigacije D-01 i D-02"))
