"""API9 – usporedba dokumentiranih operacija s lokalnim Flask registrom."""

import re
import sys

from lab import LocalTest, ROOT, run


class InventoryTests(LocalTest):
    def test_01_inventory(self):
        """API9-01 · Svaka dokumentirana operacija postoji u Flasku i obratno"""
        self.step = "Čitanje API tablice u README.md"
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        documented = set(re.findall(r"^([A-Z]+)\s*\|\s*`(/[^`]+|/)`\s*\|", readme, re.MULTILINE))
        self.assertTrue(documented)
        actual = set()
        for rule in self.app.url_map.iter_rules():
            if rule.endpoint == "static":
                continue
            path = re.sub(r"<int:(note_id|user_id)>", "{id}", rule.rule)
            for method in rule.methods - {"OPTIONS", "HEAD"}:
                actual.add((method, path))
        self.http.append(f"README {len(documented)}, Flask {len(actual)}")
        for label, difference in [("Samo u Flasku", actual - documented),
                                  ("Samo u README-u", documented - actual)]:
            for method, path in sorted(difference):
                self.http.append(f"{label} {method} {path}")
        self.step = "Usporedba metoda i putanja"
        self.assertEqual(documented, actual)


if __name__ == "__main__":
    sys.exit(run(InventoryTests, "API9_INVENTORY", "API9:2023 Improper Inventory Management",
                 pending=[("API9-02 · Usklađenost izdanja između računala i VM-a",
                           "Usporediti Git reviziju i lokalne izmjene na oba računala")]))
