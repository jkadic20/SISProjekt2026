"""API4 – mala, unaprijed ograničena mjerenja u testnom klijentu."""

import json
import sys

from lab import LocalTest, run


LIMIT = 64 * 1024


class ResourceTests(LocalTest):
    def check_size(self, size, expected):
        token = self.account(1)
        self.step = "Postavka MAX_CONTENT_LENGTH"
        self.assertEqual(self.app.config["MAX_CONTENT_LENGTH"], LIMIT)
        # Duljina uključuje UTF-8 naslov i sav JSON zapis.
        note = {"title": "Bilješka", "content": ""}
        overhead = len(json.dumps(note, ensure_ascii=False).encode("utf-8"))
        note["content"] = "a" * (size - overhead)
        body = json.dumps(note, ensure_ascii=False).encode("utf-8")
        self.assertEqual(len(body), size)
        response = self.raw("POST", "/notes", None, token=token, data=body, content_type="application/json")
        self.step = "HTTP odgovor i broj spremljenih bilješki"
        rows = self.db.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        self.http.append(f"Broj zapisa u bazi {rows}")
        self.assertEqual((response.status_code, rows), (expected, 1 if expected == 201 else 0))

    def test_01_below(self):
        """API4-01 · 65 535 bajtova, odgovor 201 i jedan zapis"""
        self.check_size(LIMIT - 1, 201)

    def test_02_limit(self):
        """API4-02 · 65 536 bajtova, odgovor 201 i jedan zapis"""
        self.check_size(LIMIT, 201)

    def test_03_above(self):
        """API4-03 · 65 537 bajtova, odgovor 413 bez upisa"""
        self.check_size(LIMIT + 1, 413)

    def test_04_observation(self):
        """API4-04 · Popis 200 s jednom pa tri bilješke, mjerenje veličine odgovora"""
        token = self.account(1)
        for added, total in [(1, 1), (2, 3)]:
            self.db.executemany("INSERT INTO notes (user_id,title,content) VALUES (1,?,?)",
                                [("Naslov", "Tekst")] * added)
            self.db.commit()
            response = self.raw("GET", "/notes", 200, token=token)
            self.http.append(f"{total} zapisa, {len(response.data)} B")
            self.assertEqual(len(response.get_json()), total)


if __name__ == "__main__":
    sys.exit(run(ResourceTests, "API4_RESOURCES", "API4:2023 Unrestricted Resource Consumption",
                 pending=[("API4-05 · Kvote i straničenje", "Nije definiran prag potrošnje resursa")]))
