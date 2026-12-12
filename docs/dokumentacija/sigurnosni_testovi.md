# SISNotes – pokretanje provjera API1–API10

Za cijeli skup dovoljna je jedna naredba. Skripte koriste postojeće ovisnosti projekta, Flaskov testni klijent i privremene SQLite datoteke. Nisu potrebni pokrenuti Flask i Streamlit, pristup internetu, popunjavanje baze ni korisničke lozinke. Pokretanje je predviđeno za projektno virtualno okruženje s Pythonom 3.12 ili 3.13.

## Pokretanje

U Ubuntu VM-u iz korijena projekta izvršiti svaku naredbu zasebno.

```bash
source .venv/bin/activate
python -B tests/security/run_all.py
```

U Windows PowerShellu iz korijena projekta dovoljna je sljedeća naredba.

```powershell
.\.venv\Scripts\python.exe -B tests/security/run_all.py
```

Opcija `-B` sprječava zapisivanje Pythonova predmemoriranog koda. `API_BASE_URL` zadaje adresu simuliranog zahtjeva (zadano `http://127.0.0.1:5000/api`). Adresa mora završavati putanjom `/api`. Sve se izvršava u lokalnom procesu bez HTTP veze s upisanim poslužiteljem.

## Rezultati

Zadnji ispisani redak pokazuje putanju do `SAZETAK.md`. Svako zajedničko pokretanje stvara novu mapu u `docs/sigurnosni_izvjestaji/` s nazivom platforme i vremenom pokretanja. Sažetak sadrži poveznice na deset izvještaja. Za predaju rezultata iz Ubuntua izdvojiti cijelu odgovarajuću mapu `linux_…`, uključujući pojedinačne izvještaje.

| Izlazni kod | Značenje |
| --- | --- |
| 0 | Nema FAIL ni ERROR. Provjeriti i stavke NOT TESTED. |
| 1 | Barem jedna izvedena provjera nije zadovoljila kriterij. |
| 2 | Došlo je do pogreške pri izvođenju ili izradi pojedinačnog izvještaja. |

Svaki redak predstavlja jedan scenarij, koji može uključivati više provjera. PASS potvrđuje samo opisani kriterij. FAIL jedne kategorije ne prekida ostale. N/A označava obrazloženu neprimjenjivost. NOT TESTED označava otvoreno pitanje ili provjeru koju lokalni skup ne izvodi. Usporediti operacijski sustav, reviziju, lokalne izmjene i verzije ovisnosti prije usporedbe rezultata dvaju računala.

## Pojedinačne provjere

Svaka kategorija ima vlastitu skriptu i pokreće se bez dodatnih argumenata. Primjer je `python -B tests/security/api7_ssrf.py`. Pojedinačni izvještaj tada nastaje izravno u `docs/sigurnosni_izvjestaji/`.

| OWASP | Skripta | Što se provjerava |
| --- | --- | --- |
| API1 | `api1_bola.py` | [Vlasništvo nad bilješkama](#api1-bola) za četiri računa, HTTP odgovori i stanje podataka. |
| API2 | `api2_auth.py` | Prijava, identitet, trajanje i istek JWT-a, uklonjeni račun i simulirana odjava iz Streamlita. |
| API3 | `api3_properties.py` | Dopuštena polja, odbijanje dodatnih polja i očuvanost podataka. |
| API4 | `api4_resources.py` | Tri pojedinačne provjere granice veličine JSON-a te mjerenje dvaju malih popisa bez testa opterećenja. |
| API5 | `api5_roles.py` | Administratorske funkcije bez prijave i za sve tri uloge, uključujući zabranu brisanja vlastitog računa. |
| API6 | `api6_flow.py` | Posljedice jednog dopuštenog brisanja u privremenoj bazi. Pravilo učestalosti brisanja ostaje otvoreno. |
| API7 | `api7_ssrf.py` | Vrijedi li raniji pregled toka podataka o dohvaćanju udaljenog sadržaja? |
| API8 | `api8_config.py` | Postavka DEBUG u lokalnoj aplikaciji i sadržaj odgovora 404 i 405. |
| API9 | `api9_inventory.py` | Usporedba metoda i putanja u README-u i Flasku bez automatskih HEAD, OPTIONS i statičke rute. |
| API10 | `api10_unsafe_consumption.py` | Vrijedi li raniji pregled integracija Flask backenda s drugim API-jima? |

Za API7 i API10 osnova je [ručna analiza koda](owasp_api_top_10_2023.md). Obje skripte koriste zajedničku funkciju u [lab.py](../../tests/security/lab.py) koja uspoređuje skup i SHA-256 sažetke pregledanih Python datoteka backenda uz ujednačene prijelome redaka. Ako se kod promijeni, oznaka prelazi iz N/A u NOT TESTED do novog pregleda. Ova provjera ne otkriva samostalno nove tokove podataka.

### API1 BOLA

Provjeru vlasništva nad bilješkama možete pokrenuti zasebno naredbom `python -B tests/security/api1_bola.py`. Svaki slučaj koristi novu privremenu SQLite bazu i zaseban JWT ključ. Aplikacija izdaje testni token bez pozivanja prijave. Prijava se provjerava u API2, a administratorske ovlasti u API5.

| Scenariji | Očekivanje | Broj slučajeva |
| --- | --- | ---: |
| API1-01 do API1-06 | Svaki od četiri računa može dohvatiti popis, čitati, stvarati, mijenjati i brisati vlastite bilješke. | 24 |
| API1-07 | Dva računa s ulogom `user` nemaju pristup bilješkama drugih računa. | 24 |
| API1-08 | Isto ograničenje vrijedi za `admin`. | 12 |
| API1-09 | Isto ograničenje vrijedi za `vip_user`. | 12 |
| **Ukupno** | | **72** |

API1-10 provjerava ostaju li sve bilješke nepromijenjene nakon odbijenog zahtjeva. U [Ubuntu izvještaju API1](../sigurnosni_izvjestaji/linux_20261212_172009_274553/API1_BOLA_20261212_172009_398195_+0000.md) oznaka `+ 10` pojavljuje se u 48 slučajeva API1-07 do API1-09. Ti su slučajevi već uključeni u ukupni broj.

## Prijenos u laboratorij

Prenijeti sve `.py` datoteke iz `tests/security/` zajedno, uključujući `lab.py`, te zadržati istu verziju ostatka projekta. Upute za SIS-API-LAB traže Host-only mrežu bez interneta. Za jedan prijenos može se pripremiti Git paket nakon lokalnog commita i prenijeti ga odobrenim putem u laboratorij. Prije izvođenja usporediti Git revizije i provjeriti izolaciju prema uputama za VM. Samo pokretanje testova ne mijenja Git indeks, ne radi commit i ne šalje podatke na GitHub.
