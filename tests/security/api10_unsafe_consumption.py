"""API10 – provjera primjenjivosti pri korištenju podataka drugih API-ja."""

import sys

from lab import check_applicability


if __name__ == "__main__":
    sys.exit(check_applicability(
        "API10_UNSAFE_CONSUMPTION",
        "Unsafe Consumption of APIs",
        "Flask ne koristi odgovore drugih API-ja. Streamlit je klijent.",
    ))
