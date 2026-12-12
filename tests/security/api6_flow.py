"""API6 – opseg posljedica jednog dopuštenog brisanja u privremenoj bazi."""

import sys

from lab import LocalTest, run


class FlowTests(LocalTest):
    def test_01_cascade(self):
        """API6-01 · Jedno brisanje 200 uklanja samo odabrani račun i njegove bilješke"""
        admin = self.account(1, "admin")
        self.account(2)
        self.account(3, "vip_user")
        self.db.executemany("INSERT INTO notes (user_id,title,content) VALUES (?,'Naslov','Tekst')",
                            [(1,), (2,), (2,), (3,)])
        self.db.commit()
        self.step = "Strani ključevi i očekivani zapisi"
        self.assertEqual(self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        keep_users = self.db.execute("SELECT * FROM users WHERE id != 2 ORDER BY id").fetchall()
        keep_notes = self.db.execute("SELECT * FROM notes WHERE user_id != 2 ORDER BY id").fetchall()
        self.request("DELETE", "/admin/users/2", 200, token=admin)
        self.step = "Preostali računi i bilješke"
        self.assertEqual(self.db.execute("SELECT * FROM users ORDER BY id").fetchall(), keep_users)
        self.assertEqual(self.db.execute("SELECT * FROM notes ORDER BY id").fetchall(), keep_notes)


if __name__ == "__main__":
    sys.exit(run(FlowTests, "API6_FLOW", "API6:2023 Unrestricted Access to Sensitive Business Flows",
                 pending=[("API6-02 · Kontrola ponavljanja brisanja",
                           "Nisu definirani prag i način odobrenja. Provjeren je samo učinak jedne radnje.")]))
