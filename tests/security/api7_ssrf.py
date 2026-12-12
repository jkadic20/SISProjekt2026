"""API7 – provjera primjenjivosti SSRF-a na dohvat udaljenih sadržaja."""

import sys

from lab import check_applicability


if __name__ == "__main__":
    sys.exit(check_applicability(
        "API7_SSRF",
        "Server Side Request Forgery",
        "Flask ne dohvaća sadržaj s korisnički zadanih adresa.",
    ))
