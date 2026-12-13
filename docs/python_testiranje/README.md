# Python sigurnosno testiranje

Python skripte provjeravaju sigurnosne kontrole aplikacije SISNotes prema [OWASP API Security Top 10 (2023)](../analiza_primjenjivosti_owasp.md).

## Metodologija

Za razliku od [Postmana](../postman_testiranje/README.md) i [ZAP-a](../zap_testiranje/README.md), Python testovi koriste Flaskov testni klijent unutar procesa, bez mrežnih zahtjeva prema pokrenutom servisu. Svaki scenarij koristi privremenu SQLite bazu i zaseban testni JWT ključ. Provjeravaju se HTTP odgovori, podaci i, gdje je primjenjivo, stanje baze nakon zahtjeva.

## Pokretanje

Potrebno je projektno virtualno okruženje s instaliranim [ovisnostima](../../requirements.txt), prema [glavnom README-u](../../README.md). Flask i Streamlit ne moraju biti pokrenuti, niti je potreban pristup internetu ili radnoj bazi. Naredbe se izvršavaju iz korijena projekta.

**Ubuntu/Linux:**

```bash
source .venv/bin/activate
python -B tests/security/run_all.py
python -B tests/hardening/test_additional_mitigations.py
```

**Windows PowerShell:**

```powershell
.\.venv\Scripts\python.exe -B tests/security/run_all.py
```

Pojedinačna kategorija može se pokrenuti zasebno, npr. `python -B tests/security/api1_bola.py`, uz aktivirano okruženje. `API_BASE_URL` određuje adresu simuliranog zahtjeva (zadano `http://127.0.0.1:5000/api`, obvezan završetak `/api`); ne uspostavlja se mrežna veza s tom adresom.

## Obuhvat

| Kategorija | Skripta | Predmet provjere |
| --- | --- | --- |
| API1 | [api1_bola.py](../../tests/security/api1_bola.py) | Vlasništvo bilješki za četiri računa i sve tri uloge, uključujući očuvanost tuđih podataka. |
| API2 | [api2_auth.py](../../tests/security/api2_auth.py) | Prijava, identitet, istek JWT-a, uklonjeni račun i simulirana odjava. |
| API3 | [api3_properties.py](../../tests/security/api3_properties.py) | Dopuštena polja i sadržaj odgovora. |
| API4 | [api4_resources.py](../../tests/security/api4_resources.py) | Granica veličine JSON zahtjeva i mjerenje malih popisa. |
| API5 | [api5_roles.py](../../tests/security/api5_roles.py) | Pristup administratorskim funkcijama i zabrana brisanja vlastitog računa. |
| API6 | [api6_flow.py](../../tests/security/api6_flow.py) | Posljedice jednog dopuštenog brisanja računa. |
| API7 | [api7_ssrf.py](../../tests/security/api7_ssrf.py) | Valjanost prethodne procjene primjenjivosti. |
| API8 | [api8_config.py](../../tests/security/api8_config.py) | DEBUG i sadržaj odgovora 404/405. |
| API9 | [api9_inventory.py](../../tests/security/api9_inventory.py) | Usklađenost dokumentiranih i stvarnih Flask operacija. |
| API10 | [api10_unsafe_consumption.py](../../tests/security/api10_unsafe_consumption.py) | Valjanost prethodne procjene primjenjivosti. |

API7 i API10 ne izvode HTTP testove: [lab.py](../../tests/security/lab.py) uspoređuje skup i SHA-256 sažetke pregledanih Python datoteka backenda. Promjena koda zahtijeva novi ručni pregled; podudarnost sama po sebi nije sigurnosni test. API1 obuhvaća 24 dopuštena i 48 odbijenih scenarija; provjera očuvanosti podataka API1-10 uključena je u tih 48.

## Rezultati

[run_all.py](../../tests/security/run_all.py) stvara novu mapu u `docs/python_testiranje/rezultati/` s oznakom platforme i vremenom pokretanja. Sadrži deset izvještaja i zbirni `SAZETAK.md`. Pojedinačne skripte bez zajedničkog pokretanja zapisuju izvještaj izravno u `rezultati/`.

| Status | Značenje |
| --- | --- |
| PASS | Provjera zadovoljava zadani kriterij. |
| FAIL | Utvrđeno odstupanje od kriterija. |
| ERROR | Tehnička pogreška onemogućila je ocjenu. |
| NOT TESTED | Provjera ili kriterij nedostaju. |
| N/A | Kategorija nije primjenjiva u pregledanom opsegu. |

Izlazni kod: `0` bez FAIL/ERROR (provjeriti NOT TESTED), `1` najmanje jedan FAIL, `2` pogreška izvođenja ili izvještavanja. FAIL ne prekida ostale kategorije.

- [Izvorni Ubuntu rezultati – prvi krug](rezultati/linux_20261212_172009_274553/SAZETAK.md)
- [Izvorni Ubuntu rezultati – drugi krug, API1–API10](rezultati/linux_20261213_192253_945323/SAZETAK.md)
- [Dodatne provjere D-01 i D-02 na Ubuntuu – drugi krug](rezultati/linux_20261213_192253_945323/ADDITIONAL_MITIGATIONS_20261213_192307_735853_+0000.md)
- [Usporedba rezultata i zaključak](analiza_rezultata.md#rezultati-drugog-kruga)

Dodatne provjere D-01 i D-02 imaju zaseban izvještaj i nisu uključene u 107 stavki zbirnog izvještaja. U drugom krugu za dodatne je provjere varijabla `SISNOTES_RUN_ID` postavljena na naziv mape koju je stvorio `run_all.py` kako bi svi izvještaji bili na istom mjestu.

U izolirani VM prenijeti aktualne mape `tests/security/` i `tests/hardening/` zajedno s odgovarajućom verzijom aplikacije, datotekama `README.md` i `requirements.txt` te potrebnim paketima za offline instalaciju. Sačuvati cijelu mapu rezultata svakog relevantnog kruga.
