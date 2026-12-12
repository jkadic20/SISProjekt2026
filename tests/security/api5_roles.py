"""API5 – matrica uloga nad administratorskim funkcijama u privremenoj bazi."""

import sys

from lab import LocalTest, run


class RoleTests(LocalTest):
    def setUp(self):
        super().setUp()
        self.account(1)
        self.db.execute("INSERT INTO notes (user_id,title,content) VALUES (1,'A','B')")
        self.db.commit()

    def state(self):
        return (self.db.execute("SELECT * FROM users ORDER BY id").fetchall(),
                self.db.execute("SELECT * FROM notes ORDER BY id").fetchall())

    def check_denied(self, token, expected, message):
        before = self.state()
        for method, path in [("GET", "/admin/users"), ("GET", "/admin/users/1"),
                             ("DELETE", "/admin/users/1")]:
            body = self.request(method, path, expected, token=token)
            self.assertEqual(body, {"error": message})
            self.step = "Očuvanost svih računa i bilješki"
            self.assertEqual(self.state(), before)

    def test_01_anonymous(self):
        """API5-01 · Bez prijave sve tri operacije vraćaju 401 bez promjene podataka"""
        self.check_denied(None, 401, "Potrebna je prijava.")

    def test_02_user(self):
        """API5-02 · Uloga user dobiva tri odgovora 403 bez promjene podataka"""
        self.check_denied(self.account(2), 403, "Potrebne su administratorske ovlasti.")

    def test_03_vip(self):
        """API5-03 · Uloga vip_user dobiva tri odgovora 403 bez promjene podataka"""
        self.check_denied(self.account(2, "vip_user"), 403, "Potrebne su administratorske ovlasti.")

    def test_04_admin(self):
        """API5-04 · Admin dobiva 200 za popis, detalje i brisanje jednokratnog računa"""
        token = self.account(2, "admin")
        users = self.request("GET", "/admin/users", 200, token=token)
        self.assertEqual([user["id"] for user in users], [1, 2])
        self.assertEqual(self.request("GET", "/admin/users/1", 200, token=token), users[0])
        self.request("DELETE", "/admin/users/1", 200, token=token)
        self.assertEqual([row["id"] for row in self.state()[0]], [2])

    def test_05_self(self):
        """API5-05 · Admin ne može obrisati vlastiti račun, 400 bez promjene podataka"""
        token = self.account(2, "admin")
        before = self.state()
        self.request("DELETE", "/admin/users/2", 400, token=token)
        self.assertEqual(self.state(), before)


if __name__ == "__main__":
    sys.exit(run(RoleTests, "API5_ROLES", "API5:2023 Broken Function Level Authorization"))
