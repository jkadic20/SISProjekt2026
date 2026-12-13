# SISNotes – sigurnosne mitigacije u verziji 2.0

Verzija 2.0 aplikacije SISNotes obuhvaća pet obaveznih i dvije dodatne sigurnosne mitigacije. Zadržana je postojeća arhitektura Flask REST API-ja, SQLite baze i Streamlit korisničkog sučelja, kao i jednosatno trajanje JWT tokena te izolirano VirtualBox okruženje.

## 1. Implementirane mitigacije

### M-01 – Ograničavanje veličine HTTP zahtjeva (API4)

Maksimalna veličina tijela HTTP zahtjeva iznosi 64 KiB (65 536 bajtova). Centralizirana provjera prije izvršavanja endpointa odbija prevelike zahtjeve s HTTP statusom 413, čime se sprječava njihov upis u bazu. Ažurirane verzije Flaska i Werkzeuga te ograničenje na razini Waitress poslužitelja pružaju dodatnu zaštitu pri čitanju tijela zahtjeva.

Datoteke: `backend/app.py`, `requirements.txt`.

### M-02 – Ograničavanje pokušaja prijave (API2, API4)

Dopušteno je najviše 10 neuspješnih pokušaja prijave po korisničkom imenu i 30 po IP adresi unutar pomičnog vremenskog prozora od 60 sekundi. Nakon dostizanja ograničenja API vraća HTTP 429 i zaglavlje `Retry-After`. Sinkronizacija dretvi i rezervacija aktivnih pokušaja sprječavaju zaobilaženje ograničenja konkurentnim zahtjevima. Uspješna prijava poništava dovršene neuspješne pokušaje za korisničko ime, ali ne i za IP adresu.

Datoteke: `backend/app.py`, `backend/rate_limit.py`.

### M-03 – Sigurnosna HTTP zaglavlja (API8)

Flask centralizirano dodaje sljedeća zaglavlja odgovorima, uključujući odgovore s pogreškama koje sam generira:

| Zaglavlje | Svrha |
| --- | --- |
| `X-Content-Type-Options: nosniff` | Sprječava određena pogrešna preglednička tumačenja tipa sadržaja. |
| `X-Frame-Options: DENY` | Zabranjuje prikaz odgovora unutar frameova. |
| `Cache-Control: no-store` | Upućuje klijente i posredničke cacheove da ne pohranjuju odgovore. |

Datoteka: `backend/app.py`.

### M-04 – WSGI poslužitelj i prikrivanje verzije (API8)

Aplikacija koristi Waitress WSGI poslužitelj s četiri radne dretve, portom 5000 i postojećom konfiguracijom `FLASK_HOST`. Identitet poslužitelja postavljen je na `SISNotes` radi sprječavanja nepotrebnog otkrivanja verzija tehnologija kroz zaglavlje `Server`. Waitressov prag veličine tijela iznosi 65 537 B jer verzija 3.0.2 odbija i veličinu jednaku pragu; Flaskov limit ostaje 65 536 B.

Datoteke: `backend/app.py`, `requirements.txt`, `README.md`, `UputeZaImportImage-a.md`.

### M-05 – Sigurno prikazivanje sadržaja bilješki (potencijalni XSS, API8)

Naslov i sadržaj bilješki prikazuju se kao običan tekst pomoću `st.text()`. Korisnički HTML i programski kod mogu se pohraniti u izvornom obliku bez interpretacije Markdowna ili HTML-a na tim mjestima prikaza. SQLite podaci i JSON odgovori zadržavaju izvorni sadržaj. ZAP upozorenje na potencijalni pohranjeni XSS samo po sebi nije dokaz izvršavanja skripte; siguran prikaz potrebno je potvrditi u pregledniku.

Datoteka: `frontend/index.py`.

### D-01 – Opoziv JWT tokena nakon odjave (API2)

Svaki JWT sadrži jedinstveni identifikator `jti`. Endpoint `POST /api/logout` evidentira opoziv trenutačnog tokena u SQLite tablici `revoked_tokens`, zajedno s vremenom isteka. Zaštićeni endpointovi provjeravaju je li token opozvan i u tom slučaju vraćaju HTTP 401. Opoziv ne utječe na druge aktivne tokene istog korisnika. Istekli zapisi uklanjaju se pri uspješnoj odjavi, a frontend poziva endpoint za odjavu prije čišćenja sesije.

Datoteke: `backend/app.py`, `backend/auth.py`, `backend/database/schema.sql`, `frontend/index.py`, `README.md`.

### D-02 – Ograničavanje broja bilješki (API4)

Svaki korisnik može imati najviše 100 bilješki. Provjera kvote i upis izvršavaju se unutar jedne SQLite naredbe radi sprječavanja prekoračenja kvote konkurentnim zahtjevima. Nakon dostizanja kvote API vraća HTTP 409. Čitanje, uređivanje i brisanje postojećih bilješki ostaju dostupni, a brisanje oslobađa mjesto za novu bilješku. Indeks nad stupcem `user_id` olakšava dohvaćanje i brojanje korisničkih bilješki.

Datoteke: `backend/app.py`, `backend/database/database.py`, `backend/database/schema.sql`, `README.md`.

## 2. Biblioteke i ovisnosti

| Biblioteka | Verzija u 2.0 | Status | Namjena |
| --- | --- | --- | --- |
| Flask | 3.1.3 | Ažurirana | REST API i ograničavanje tijela zahtjeva. |
| Werkzeug | 3.1.9 | Ažurirana | Obrada HTTP zahtjeva i provjera veličine ulaznog toka. |
| itsdangerous | 2.2.0 | Ažurirana | Kompatibilna ovisnost Flaska. |
| blinker | 1.9.0 | Dodana | Ovisnost Flaska za signalizaciju događaja. |
| Waitress | 3.0.2 | Dodana | Višedretveni WSGI poslužitelj za Windows i Linux. |

Rate limiting koristi standardnu Python biblioteku, dok opoziv tokena i kvota koriste postojeću SQLite bazu. Dodatna infrastruktura nije potrebna.

## 3. Sigurnosno testiranje

Postojeći skup obuhvaća 107 Python provjera, 85 Postman provjera i OWASP ZAP skeniranje. Za dodatne mitigacije D-01 i D-02 implementirane su dvije testne metode u datoteci `tests/hardening/test_additional_mitigations.py`.

| Test | Mitigacija | Provjera |
| --- | --- | --- |
| `test_jwt_revocation` | D-01 | Opozvani token vraća 401, drugi token istog korisnika ostaje valjan, a opoziv je evidentiran u SQLite bazi do isteka tokena. |
| `test_note_quota` | D-02 | Stota bilješka prolazi, 101. vraća 409 bez upisa; kvote su neovisne, uređivanje i brisanje ostaju mogući te brisanje oslobađa mjesto. |

Oba testa koriste Flask `test_client` i privremene SQLite baze.

| Mitigacija | Predviđena metoda verifikacije |
| --- | --- |
| M-01 | Python API4-01–03 i Postman V-08; mrežna provjera graničnih veličina. |
| M-02 | Postman V-01; provjera ograničenja pokušaja prijave. |
| M-03 | Postman V-02, V-03, V-05 i ZAP. |
| M-04 | Postman V-04 i ZAP. |
| M-05 | ZAP i ručna provjera prikaza u Streamlitu. |
| D-01 | `test_jwt_revocation`. |
| D-02 | `test_note_quota`. |

Pokretanje Python testova iz korijena projekta:

`python -B tests/security/run_all.py`
`python -B tests/hardening/test_additional_mitigations.py`

Obje naredbe koriste zajedničku funkciju za izvještavanje iz `tests/security/lab.py`. Dodatni testovi generiraju zaseban Markdown izvještaj `ADDITIONAL_MITIGATIONS_<vrijeme>.md` u direktoriju `docs/python_testiranje/rezultati/`, s HTTP statusima, ishodima provjera, Git revizijom i verzijama relevantnih biblioteka. Ne ulaze u zbirni izvještaj izvornih 107 provjera. Za lokalne Python testove nije potrebno pokretati backend ni frontend.

Izvorne provjere API2-09 i API4-05 imaju status NOT TESTED. Dodatni testovi zasebno provjeravaju opoziv i kvotu. Straničenje nije obuhvaćeno. Ponovljena ručna procjena primjenjivosti API7 i API10 dokumentirana je u [analizi drugog kruga](python_testiranje/analiza_rezultata.md#rezultati-drugog-kruga).

**Drugi krug, 13. prosinca 2026.** Na Ubuntu VM-u [izvorni Python skup](python_testiranje/rezultati/linux_20261213_192253_945323/SAZETAK.md) zabilježio je 98 PASS, 0 FAIL, 0 ERROR i 9 NOT TESTED. [Obje dodatne provjere](python_testiranje/rezultati/linux_20261213_192253_945323/ADDITIONAL_MITIGATIONS_20261213_192307_735853_+0000.md) završile su s PASS. Dostupni su i izvještaji [Postmana](postman_testiranje/Postman_report_krug2.json) i [ZAP-a](zap_testiranje/ZAP_report_krug2.html). Ručna provjera prikaza u Streamlitu nije dokumentirana.

## 4. Pokretanje aplikacije

U aktivnom virtualnom okruženju instalirati ovisnosti i provjeriti kompatibilnost:

`python -m pip install -r requirements.txt`
`python -m pip check`

Pokretanje backenda i frontenda u zasebnim terminalima:

`python backend/app.py`
`python -m streamlit run frontend/index.py`

Pri pokretanju backenda inicijalizacija sheme kreira potrebnu tablicu i indekse bez brisanja postojećih podataka. JWT tokeni bez identifikatora `jti` nisu valjani, pa je potrebna ponovna prijava. U izoliranom VM-u instalacijski paketi mogu se pripremiti za offline instalaciju.

## 5. Ograničenja zaštite

- Rate limiting djeluje unutar jednog procesa i koristi najviše 4096 ključeva u memoriji. Ponovno pokretanje poslužitelja poništava brojače. Dijeljena IP adresa ili namjerno blokiranje računa mogu privremeno ograničiti legitimne prijave.
- Waitress može odbiti chunked zahtjev blizu granice zbog prijenosnih okvira. Odgovori 413 koje generira sam poslužitelj ne moraju imati JSON oblik ni Flaskova sigurnosna zaglavlja.
- CSP nije konfiguriran; Streamlit zasebno generira korisničko sučelje. XSS upozorenje može ostati prisutno u ZAP izvještaju.
- Opoziv tokena ne prekida zahtjeve koji su već prošli autentikaciju. Ako mrežna odjava ne uspije, frontend upozorava da opoziv nije potvrđen.
- Postojeće bilješke iznad kvote ostaju sačuvane, ali stvaranje novih nije moguće dok broj ne padne ispod 100.
- Straničenje i HTTPS/TLS nisu implementirani. Aplikacija je namijenjena kontroliranom izoliranom laboratoriju.

## Literatura

- [Flask 3.1.3](https://pypi.org/project/Flask/3.1.3/)
- [Werkzeug 3.1.9](https://pypi.org/project/Werkzeug/3.1.9/)
- [Waitress – konfiguracijske postavke](https://docs.pylonsproject.org/projects/waitress/en/stable/arguments.html)
- [Waitress 3.0.2 – obrada HTTP zahtjeva](https://github.com/Pylons/waitress/blob/v3.0.2/src/waitress/parser.py)
