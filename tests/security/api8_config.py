"""API8 – lokalne postavke i odgovori na uobičajene pogreške."""

import sys

from lab import LocalTest, run


class ConfigurationTests(LocalTest):
    def test_01_debug(self):
        """API8-01 · U uvezenoj Flask aplikaciji isključen je DEBUG"""
        self.step = "Postavka DEBUG"
        self.assertFalse(self.app.debug)

    def check_error(self, method, path, status):
        response = self.raw(method, path, status)
        self.step = "Bez ispisa stoga, putanje izvora i testnog ključa"
        text = response.get_data(as_text=True)
        for marker in ("Traceback (most recent call last)", "Werkzeug Debugger",
                       self.app.root_path, self.app.config["JWT_SECRET"]):
            self.assertNotIn(marker, text)

    def test_02_not_found(self):
        """API8-02 · Nepostojeća testna putanja vraća 404 bez detalja aplikacije"""
        self.check_error("GET", "/nepostojeca-testna-putanja", 404)

    def test_03_method(self):
        """API8-03 · GET na ruti za prijavu vraća 405 bez detalja aplikacije"""
        self.check_error("GET", "/login", 405)


if __name__ == "__main__":
    sys.exit(run(ConfigurationTests, "API8_CONFIG", "API8:2023 Security Misconfiguration", pending=[
        ("API8-04 · Izolacija VM-a, mrežna sučelja i prijenos podataka", "Zahtijeva provjeru u VM-u"),
        ("API8-05 · Upravljanje ključem u pokrenutom servisu", "Testovi koriste zaseban privremeni ključ"),
    ]))
