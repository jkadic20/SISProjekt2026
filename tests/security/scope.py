"""API7 i API10 – vrijedi li ranija ručna procjena opsega za isti Flask kod?"""

import argparse
from hashlib import sha256
import sys

from lab import ROOT, run


# Pregled iz docs/owasp_api_top_10_2023.md. Sažetke ažurirati tek nakon ponovnog pregleda.
REVIEWED = {
    "app.py": "2ef38bbeeb8bacaf0d858d973e77a5a4eb0b48cd35c56526225e82bcf8a8ad8a",
    "auth.py": "cc937f3501f8982d4e45b599b6f06a22da9c270c988ab62dec96307e027aef5b",
    "database/database.py": "93588588038ecb5ac60ae6358aa6d6cd6a6325c2805cb52df7e6360fc98546db",
    "database/seed.py": "094626696db76310808f0b8c0f7a6cc217cd944f7b122da9d24093e80e1d576d",
}
SCOPES = {
    "7": ("Server Side Request Forgery", "Flask ne dohvaća sadržaj s korisnički zadanih adresa."),
    "10": ("Unsafe Consumption of APIs", "Flask ne koristi odgovore drugih API-ja. Streamlit je klijent."),
}


def assess(number):
    title, reason = SCOPES[number]
    label = f"API{number} · Primjenjivost na Flask backend"
    backend = ROOT / "backend"
    # Čitanje teksta ujednačava prijelome redaka na Windowsu i Linuxu.
    current = {
        path.relative_to(backend).as_posix(): sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
        for path in backend.rglob("*.py")
    }
    name = f"API{number}_SCOPE"
    heading = f"API{number}:2023 {title}"
    if current != REVIEWED:
        return run(None, name, heading, pending=[(label, "Kod se razlikuje. Ponoviti pregled toka podataka.")])
    return run(None, name, heading, excluded=[(label, reason + " Pregledane Python datoteke su nepromijenjene.")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("category", choices=SCOPES)
    sys.exit(assess(parser.parse_args().category))
