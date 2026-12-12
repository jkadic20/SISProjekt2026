"""API2 – životni ciklus prijave jednog privremenog korisnika."""

from datetime import datetime, timedelta, timezone
import runpy
import secrets
import sys
from unittest.mock import Mock, patch

from lab import LocalTest, ROOT, run


class AuthenticationTests(LocalTest):
    def setUp(self):
        super().setUp()
        from werkzeug.security import generate_password_hash

        self.user = {"id": 1, "username": "student", "role": "user"}
        self.credentials = {"username": "student", "password": secrets.token_hex(16)}
        self.db.execute(
            "INSERT INTO users (id, username, email, password_hash) VALUES (1, ?, ?, ?)",
            ("student", "student@example.test", generate_password_hash(self.credentials["password"])),
        )
        self.db.commit()

    def login(self):
        body = self.request("POST", "/login", 200, data=self.credentials)
        self.step = "Identitet i izdavanje tokena"
        self.assertIsInstance(body, dict)
        self.assertEqual(body.get("user"), self.user)
        self.assertIsInstance(body.get("token"), str)
        self.assertTrue(body["token"])
        return body["token"]

    def test_01_login(self):
        """API2-01 · Prijava 200, potpisan JWT za testni račun vrijedi 1 sat"""
        import jwt

        issued = datetime.now(timezone.utc).replace(microsecond=0)
        with patch("auth.datetime") as clock:
            clock.now.return_value = issued
            token = self.login()
        self.step = "Potpis, identitet i trajanje JWT-a"
        try:
            claims = jwt.decode(token, self.app.config["JWT_SECRET"], algorithms=["HS256"],
                                options={"require": ["sub", "exp"]})
        except jwt.InvalidTokenError:
            self.fail("Aplikacija je izdala nevaljan JWT")
        self.assertEqual(claims["sub"], str(self.user["id"]))
        self.assertEqual(claims["exp"], int(issued.timestamp()) + 3600)

    def test_02_incomplete(self):
        """API2-02 · Nepotpuna prijava vraća 400 i samo poruku pogreške"""
        body = self.request("POST", "/login", 400, data={"username": "student"})
        self.assertEqual(body, {"error": "Unesi korisničko ime i lozinku."})

    def test_03_anonymous(self):
        """API2-03 · Bez prijave popis bilješki vraća 401"""
        body = self.request("GET", "/notes", 401)
        self.assertEqual(body, {"error": "Potrebna je prijava."})

    def test_04_active(self):
        """API2-04 · Nakon prijave 200 račun bez bilješki dobiva prazan popis i 200"""
        token = self.login()
        self.assertEqual(self.request("GET", "/notes", 200, token=token), [])

    def test_05_expired(self):
        """API2-05 · Prijava 200 prije dva sata, istekla sesija vraća 401"""
        # Pomakni samo vrijeme izdavanja. Provjera valjanosti radi sa stvarnim satom.
        with patch("auth.datetime") as clock:
            clock.now.return_value = datetime.now(timezone.utc) - timedelta(hours=2)
            token = self.login()
        body = self.request("GET", "/notes", 401, token=token)
        self.assertEqual(body, {"error": "Neispravan ili istekao token."})

    def test_06_removed_account(self):
        """API2-06 · Nakon prijave 200 i uklanjanja privremenog računa slijedi 401"""
        token = self.login()
        self.db.execute("DELETE FROM users WHERE id = ?", (self.user["id"],))
        self.db.commit()
        body = self.request("GET", "/notes", 401, token=token)
        self.assertEqual(body, {"error": "Korisnik više ne postoji."})

    def test_07_logout(self):
        """API2-07 · Odjava u sučelju poziva čišćenje sesije i ponovni prikaz"""
        # Simuliraj Streamlitov gumb i prekid izvršavanja pri st.rerun().
        class Rerun(Exception):
            pass

        self.step = "Odjava u simuliranom sučelju"
        ui = Mock()
        ui.session_state = Mock(user=self.user, token="test")
        ui.session_state.__contains__ = Mock(return_value=True)
        ui.sidebar.button.return_value = True
        ui.rerun.side_effect = Rerun
        with patch.dict(sys.modules, {"streamlit": ui, "requests": Mock()}):
            with self.assertRaises(Rerun):
                runpy.run_path(str(ROOT / "frontend" / "index.py"))
        ui.sidebar.button.assert_called_once_with("Odjava")
        ui.session_state.clear.assert_called_once_with()
        ui.rerun.assert_called_once_with()


if __name__ == "__main__":
    sys.exit(run(AuthenticationTests, "API2_AUTH", "API2:2023 Broken Authentication", pending=[
        ("API2-08 · Ograničenje učestalosti prijava", "Potrebna je provjera konfiguracije okruženja"),
        ("API2-09 · Trenutni opoziv JWT-a nakon odjave", "Pravilo opoziva nije definirano"),
    ]))
