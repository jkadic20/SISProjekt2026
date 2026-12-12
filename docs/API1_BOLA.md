# Sigurnosni testovi API1 – vlasništvo nad bilješkama

U Ubuntu VM-u iz korijena projekta s već pripremljenim okruženjem pokreni

```bash
source .venv/bin/activate
python -B tests/security/api1_bola.py
```

Opcija `-B` sprječava zapisivanje datoteka `.pyc` pri uvozu backend modula.
Ista Python naredba radi i u aktiviranom okruženju na Windowsu. Dovoljne su
postojeće ovisnosti projekta. Flask i Streamlit ne treba pokretati niti treba
popunjavati bazu. Flaskov testni klijent izvršava zahtjeve unutar procesa.
`API_BASE_URL` određuje adresu simuliranog zahtjeva (zadano
`http://127.0.0.1:5000/api`). Promjena adrese ne uspostavlja mrežnu vezu.

Svaki slučaj koristi novu privremenu SQLite datoteku u mapi `tests/` i zaseban
JWT ključ. Aplikacija izdaje testni token bez pozivanja prijave. Prijava,
mrežna konfiguracija i administratorsko upravljanje računima izvan su ove provjere.

| Scenariji | Očekivanje | Broj slučajeva |
| --- | --- | --- |
| API1-01 do 06 | Četiri računa vide samo svoje bilješke i mogu ih čitati, stvarati, mijenjati i brisati. | 24 |
| API1-07 | Dva računa s ulogom `user` nemaju pristup bilješkama drugih računa. | 24 |
| API1-08 | Isto ograničenje vrijedi za `admin`. | 12 |
| API1-09 | Isto ograničenje vrijedi za `vip_user`. | 12 |
| API1-10 | Nakon odbijanja sve bilješke ostaju nepromijenjene. | Uključeno u prethodnih 48 |

Skripta ispisuje putanju novog izvještaja `docs/sigurnosni_izvjestaji/API1_BOLA_<vrijeme>.md`.
Izlazni kod je `0` ako sve provjere prođu, `1` za FAIL i `2` ako postoji ERROR.
Pojedinosti o opsegu ostalih kategorija dostupne su u [početnoj OWASP analizi](owasp_api_top_10_2023.md).
