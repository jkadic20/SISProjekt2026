# SISNotes – primjenjivost OWASP API Security Top 10 – 2023

**Hands-On API Security Testing · Sigurnost informacijskih sustava**

Pregledana revizija `570ca96` · 12. prosinca 2026. · [Službeni popis OWASP-a](https://api-security.owasp.org/editions/2023/en/0x11-t10/)

Ovaj dokument prikazuje početnu procjenu prije izvođenja testova. Za rezultate i naknadne provjere pogledajte [analizu rezultata](analiza_rezultata.md).

## Sažetak

Sedam kategorija izravno se primjenjuje na Flask API. API6 ovisi o pravilima za administratorsko brisanje računa. API7 i API10 nemaju odgovarajući tok podataka u ovoj verziji backenda.

Pregled obuhvaća sve datoteke pod Gitom. Zaključci se temelje na kodu, konfiguraciji, dokumentaciji i definicijama regresijskih testova. U repozitoriju nema spremljenih regresijskih izvještaja. Aplikacija i testovi nisu pokrenuti, sadržaj lokalne baze nije pregledavan, a konfiguracija Ubuntu VM-a nije provjerena. Svi HTTP kodovi u nastavku označavaju **očekivanja**.

| OWASP 2023 | Primjenjivost | Status testiranja | Što treba utvrditi |
| --- | --- | --- | --- |
| API1 | Da | NOT TESTED | Je li svaka bilješka dostupna samo vlasniku u sve tri uloge? |
| API2 | Da | NOT TESTED | Kada API prihvaća prijavu i koliko dugo priznaje identitet? |
| API3 | Da | NOT TESTED | Koja polja klijent smije mijenjati i dobiti u odgovoru? |
| API4 | Da | NOT TESTED | Što ograničava veličinu zahtjeva, odgovora i količinu spremljenih podataka? |
| API5 | Da | NOT TESTED | Jesu li sve tri administratorske operacije ograničene na administratora? |
| API6 | Uvjetno | NOT TESTED | Zahtijeva li uzastopno brisanje računa dodatnu kontrolu? |
| API7 | Ne | N/A | Flask ne dohvaća resurse s korisnički zadanih adresa. |
| API8 | Da | NOT TESTED | Odgovara li stvarna konfiguracija granicama laboratorija? |
| API9 | Da | NOT TESTED | Podudaraju li se dokumentacija, kod i izdanje na VM-u? |
| API10 | Ne za Flask | N/A | Flask ne koristi druge API-je kao izvore podataka. |

## Arhitektura i pravila pristupa

Streamlit u [frontend/index.py](../../frontend/index.py) šalje HTTP zahtjeve na adresu iz `API_BASE_URL` (zadano `http://127.0.0.1:5000/api`). JWT čuva u sesiji i šalje ga u zaglavlju `Authorization`. [Flask](../../backend/app.py) obrađuje JSON, a [auth.py](../../backend/auth.py) za zaštićene rute iz SQLitea učitava trenutačnog korisnika i ulogu. [database.py](../../backend/database/database.py) uključuje strane ključeve na svakoj vezi. [schema.sql](../../backend/database/schema.sql) povezuje bilješku s jednim vlasnikom.

[README](../../README.md) i dekoratori u `backend/app.py` opisuju istih **11 izričito definiranih operacija na šest putanja**. Oznaka `{id}` predstavlja cijeli broj. U broj nisu uključene automatske metode okvira ni posluživanje statičkih datoteka.

| Putanja | Metode | Pravilo | Redci u `backend/app.py` |
| --- | --- | --- | --- |
| `/` | GET | Javno, provjera dostupnosti | 20–22 |
| `/api/login` | POST | Javno, izdavanje tokena nakon prijave | 25–45 |
| `/api/notes` | GET, POST | Prijavljeni korisnik čita i stvara vlastite bilješke | 72–78, 90–103 |
| `/api/notes/{id}` | GET, PUT, PATCH, DELETE | Samo vlasnik, uključujući administratora | 81–87, 106–162 |
| `/api/admin/users` | GET | Samo administrator | 165–172 |
| `/api/admin/users/{id}` | GET, DELETE | Samo administrator, bez brisanja vlastitog računa | 175–198 |

[Postojeća regresija](../../tests/run_regression.py) koristi Flaskov testni klijent, privremenu bazu i zaseban ključ. P0 i S1–S9 obuhvaćaju uloge `user` i `admin`. [Seed podaci](../../backend/database/seed.py) uključuju i `vip_user`, koji prema README-u ima iste ovlasti kao `user`. Regresija ne provjerava mrežnu konfiguraciju VM-a. Njezini izvještaji u `docs/regresijski_izvjestaji/` ostaju zasebni.

## API1 – [Broken Object Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/)

**Primjenjivo.** Prijava daje pristup funkcijama za bilješke, a vlasništvo određuje kojim se zapisima smije pristupiti.

- **Kod i rute.** `backend/app.py` (49–54, 72–162, 187–198), `backend/auth.py` (34–40), `backend/database/schema.sql` (11–19). Obuhvat uključuje sve operacije nad bilješkama i pravilo o vlastitom računu na `DELETE /api/admin/users/{id}`.
- **Postojeće kontrole i rizik.** Popis filtrira po `user_id`, a stvaranje preuzima vlasnika iz `g.user`. Čitanje, izmjene i brisanje povezuju ID bilješke s vlasnikom. Dio SQL uvjeta ponavlja se u odvojenim funkcijama pa pri izmjeni jednog upita može doći do odstupanja. S3, S6, S8 i S9 već provjeravaju dio pravila. S8 provjerava sve četiri metode samo u jednom smjeru.
- **Predložena provjera.** U privremenoj bazi predvidjeti po jednu označenu bilješku za svaku ulogu. Za svaku kombinaciju vlasnika i prijavljenog korisnika usporediti popis, pojedinačni odgovor i stanje zapisa. Vlasniku su dopuštene sve četiri metode (200), a stvaranje vraća 201. Za drugog korisnika očekuje se isti 404 kao za nepostojeću bilješku i nepromijenjen zapis. Za svaki slučaj krenuti od poznatog stanja. Zasebno provjeriti da pravilo o vlastitom računu čuva račun i njegove bilješke (400).

## API2 – [Broken Authentication](https://api-security.owasp.org/editions/2023/en/0xa2-broken-authentication/)

**Primjenjivo.** Sve privatne operacije ovise o prijavi i valjanosti JWT-a.

- **Kod i rute.** `backend/app.py` (11–14, 25–45), `backend/auth.py` (9–42), `frontend/index.py` (21–50, 164–171). `POST /api/login` i svih devet zaštićenih operacija.
- **Postojeće kontrole i rizik.** Prijava provjerava sažetak lozinke i vraća općenitu poruku za pogrešne podatke. JWT se izdaje na jedan sat. Dekoder dopušta HS256 i zahtijeva `sub` i `exp`. Provjerava se postoji li račun. Odjava čisti Streamlitovu sesiju. Poslužiteljski opoziv pojedinačnog tokena nije implementiran. U aplikacijskom kodu nema vidljivog ograničenja učestalosti prijava. Moguće kontrole izvan aplikacije ostaju neprovjerene.
- **Predložena provjera.** Uz S1–S3 i S7 dodati izolirane provjere isteka uz kontrolirano vrijeme i slučaj računa koji više ne postoji. Zaštićena ruta u oba slučaja treba vratiti 401 bez privatnih podataka. Provjeriti da odjava uklanja identitet i token iz sesije. Za ocjenu opoziva najprije definirati očekuje li se trenutni prestanak valjanosti. Pregledati konfiguraciju ograničenja prijava bez ponavljanja pokušaja prijave.

## API3 – [Broken Object Property Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa3-broken-object-property-level-authorization/)

**Primjenjivo.** Vlasnik smije uređivati naslov i sadržaj. Identitet vlasnika, identifikator zapisa i vremena održava poslužitelj.

- **Kod i rute.** `backend/app.py` (42–45, 57–149, 165–184), `backend/database/schema.sql`, `tests/run_regression.py` (S5, S9). `POST /api/login`, čitanje i pisanje bilješki te oba administratorska GET-a.
- **Postojeće kontrole i rizik.** `valid_note` prihvaća samo `title` i `content`. Administratorski upiti izričito biraju javna polja za administratora. Upiti za bilješke koriste `SELECT *` i pretvaraju cijeli redak u JSON. Budući interni stupac time bi mogao automatski postati dio odgovora. Trenutačna shema sama po sebi ne dokazuje otkrivanje tajnih podataka.
- **Predložena provjera.** Provjeriti da validator odbija dodatna polja (400 na razini API-ja) i da odbijeni zapis ostaje nepromijenjen. Usporediti točne skupove ključeva za popis, detalje i uspješne zapise. Bilješka trenutačno sadrži `id`, `user_id`, `title`, `content`, `created_at`, `updated_at`. Objekt `user` pri prijavi sadrži `id`, `username`, `role`, a administratorski prikaz još `email` i `created_at`. Nijedan odgovor ne smije sadržavati `password_hash`.

## API4 – [Unrestricted Resource Consumption](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/)

**Primjenjivo.** Provjera lozinke troši procesorsko vrijeme, bilješke zauzimaju prostor, a dohvat cijelog popisa zahtijeva memoriju i mrežni prijenos.

- **Kod i rute.** `backend/app.py` (14, 25–45, 57–78, 90–149, 165–172), `backend/database/schema.sql`, `frontend/index.py` (88–98). Prijava, POST/PUT/PATCH bilješki, `GET /api/notes` i `GET /api/admin/users`.
- **Postojeće kontrole i rizik.** `MAX_CONTENT_LENGTH` iznosi 65 536 bajtova za cijelo tijelo zahtjeva. Oba popisa koriste `fetchall()` bez straničenja. U kodu nema kvote broja bilješki po vlasniku ni zasebnih granica duljine naslova i sadržaja. Ograničenje pojedinačnog zahtjeva ne ograničava rast zbirke.
- **Predložena provjera.** U testnom klijentu provjeriti valjan JSON za novu bilješku neposredno ispod, na granici i iznad granice. Mjeriti bajtove konačnog JSON-a u UTF-8. Očekivati 201 do uključivo granice i 413 iznad nje, bez novog retka pri odbijanju. Na dvije male unaprijed pripremljene zbirke zabilježiti broj stavki i veličinu odgovora. Dok nema dogovorene kvote, navesti mjerenje bez proizvoljnog praga za FAIL. Nije potreban test opterećenja.

## API5 – [Broken Function Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa5-broken-function-level-authorization/)

**Primjenjivo.** Upravljanje korisnicima posebna je ovlast. Uloga se mora provjeravati u Flasku za svaku administratorsku operaciju.

- **Kod i rute.** `backend/auth.py` (34–53), `backend/app.py` (165–198), `frontend/index.py` (136–181), `backend/database/schema.sql` (7–8). `GET /api/admin/users`, `GET` i `DELETE /api/admin/users/{id}`.
- **Postojeće kontrole i rizik.** Sve tri funkcije imaju `admin_required` koji nakon autentifikacije čita ulogu iz baze. Streamlit skriva stranicu administracije drugim ulogama. S4 i S5 provjeravaju samo popis. Detalji, brisanje i uloga `vip_user` ostaju izvan tih scenarija.
- **Predložena provjera.** Usporediti sve tri operacije s matricom ispod. Za odbijene operacije potvrditi da nema podataka o računima u odgovoru i da je stanje baze očuvano. Dopušteno brisanje provjeravati isključivo nad jednokratnim računom u privremenoj bazi.

| Identitet | Popis | Detalji postojećeg računa | Brisanje drugog testnog računa |
| --- | --- | --- | --- |
| Bez prijave | 401 | 401 | 401 |
| `user` | 403 | 403 | 403 |
| `vip_user` | 403 | 403 | 403 |
| `admin` | 200 | 200 | 200 |

## API6 – [Unrestricted Access to Sensitive Business Flows](https://api-security.owasp.org/editions/2023/en/0xa6-unrestricted-access-to-sensitive-business-flows/)

**Uvjetno primjenjivo.** Brisanje računa uklanja i njegove bilješke. Čak i kada administrator ima potrebnu ovlast, niz takvih radnji može uzrokovati gubitak podataka za više korisnika. U projektu nema javnih objava, rezervacija ili kupnji. Rast privatnih bilješki primarno je pitanje potrošnje resursa iz API4.

- **Kod i ruta.** `DELETE /api/admin/users/{id}` u `backend/app.py` (187–198), `frontend/index.py` (153–161), `backend/database/database.py` (8–12), `backend/database/schema.sql` (18).
- **Postojeće kontrole i rizik.** Sučelje traži potvrdu, a API provjerava ulogu i zabranjuje brisanje vlastitog računa. U kodu nema zasebnog pravila za niz brisanja. README ne propisuje prag, ponovnu potvrdu identiteta ni dodatno odobrenje.
- **Predložena provjera.** U privremenoj bazi provjeriti jedno dopušteno brisanje. Ukloniti se smiju samo odabrani račun i njegove bilješke. To potvrđuje opseg posljedice. Za API6 posebno utvrditi zahtijeva li projekt kontrolu ponavljanja. Ako je zahtijeva, u jediničnom testu simulirati stanje na granici pravila te provjeriti da sljedeća radnja čeka odobrenje ili se odbija bez promjene podataka. Ako se takav rizik obrazloženo isključi, zabilježiti N/A. Sam izostanak praga nije dovoljan za FAIL.

## API7 – [Server Side Request Forgery](https://api-security.owasp.org/editions/2023/en/0xa7-server-side-request-forgery/)

**N/A za sadašnji Flask API.** U backendu nema rute koja na temelju korisničkog URL-a dohvaća udaljeni sadržaj.

- **Kod i rute.** `backend/app.py` (57–149), `backend/auth.py`, `backend/database/database.py`, `frontend/index.py` (7–30, 75–125). POST, PUT i PATCH bilješki zapisuju tekst. Streamlit poziva konfigurirani API.
- **Mogući budući rizik i provjera.** Pri dodavanju pregleda poveznica, uvoza s URL-a ili webhookova ponovno pregledati izvor odredišne adrese. Sada je dovoljna provjera toka podataka od naslova i sadržaja do SQLitea. Ako se uvede mrežni klijent, u izoliranom testu simulirati njegov rad i provjeriti politiku dopuštenih odredišta.

## API8 – [Security Misconfiguration](https://api-security.owasp.org/editions/2023/en/0xa8-security-misconfiguration/)

**Primjenjivo.** Mrežne postavke, tajne i način pokretanja određuju tko može pristupiti laboratorijskim podacima.

- **Kod i rute.** Sve rute, uključujući `GET /` i prijavu. `backend/app.py` (11–22, 201–205), [Streamlit konfiguracija](../../.streamlit/config.toml), `frontend/index.py` (7–30), `backend/database/seed.py`, `.gitignore`, [requirements.txt](../../requirements.txt) i `README.md`.
- **Postojeće kontrole i rizik.** Flask zadano sluša na `127.0.0.1:5000`, a Streamlit je konfiguriran na `0.0.0.0:8501`. Dostupnost izvan VM-a ovisi o mreži i vatrozidu. Zadana adresa API-ja koristi HTTP. Testni računi dokumentirani su u projektu. Bez `JWT_SECRET` proces generira vlastiti ključ pa restart poništava tokene. `.env` i lokalna baza isključeni su iz Gita.
- **Predložena provjera.** Usporediti efektivne postavke s planiranom izolacijom VM-a, uključujući adrese slušanja, zaštitu prijenosa izvan lokalnog računala, isključen način otklanjanja pogrešaka i podrijetlo ključa bez ispisa vrijednosti. Provjeriti da odgovori za nepoznatu putanju (404) i nedopuštenu metodu (405) ne otkrivaju stog poziva ili tajne. Usporediti instalirane ovisnosti s popisom projekta. Sam broj verzije nije dokaz ranjivosti.

## API9 – [Improper Inventory Management](https://api-security.owasp.org/editions/2023/en/0xa9-improper-inventory-management/)

**Primjenjivo.** Postoji jedan dokumentirani API, a razvojno okruženje i Ubuntu VM mogu imati različite revizije.

- **Kod i rute.** Svih 11 operacija iz gornjeg popisa. `backend/app.py` (17–201), `README.md`, `frontend/index.py`, `tests/run_regression.py` i `.streamlit/config.toml`.
- **Postojeće kontrole i rizik.** Metode i putanje u kodu i README-u podudaraju se u pregledanoj reviziji. Dokumentacija se održava ručno. Repozitorij ne potvrđuje koja se revizija izvršava na VM-u. Izostanak broja verzije u putanji sam za sebe nije propust.
- **Predložena provjera.** Usporediti lokalni Flaskov registar ruta (`app.url_map`) s tablicom metoda i putanja. Ujednačiti oznake parametara, odvojiti automatske HEAD i OPTIONS te zasebno evidentirati statičku rutu ako postoji. Usporediti reviziju izvornog koda i konfigurirane adrese na VM-u s očekivanim izdanjem. Zapisati razlike u oba smjera, bez pretraživanja mreže.

## API10 – [Unsafe Consumption of APIs](https://api-security.owasp.org/editions/2023/en/0xaa-unsafe-consumption-of-apis/)

**N/A za Flask.** Backend čita lokalnu bazu i lokalno provjerava JWT. Nema rute koja obrađuje odgovor drugog API-ja. Streamlit je zaseban klijent vlastitog Flask API-ja.

- **Kod i rute.** `backend/app.py`, `backend/auth.py`, `backend/database/database.py`. Na strani klijenta `frontend/index.py` (21–50, 65–72, 88–104, 136–151) obrađuje odgovore prijave, bilješki i administracije.
- **Mogući rizik i provjera.** Klijent ima vremensko ograničenje od deset sekundi i obrađuje nečitljiv JSON. Na više mjesta očekuje točno određene ključeve i tipove. Kao zasebnu provjeru robusnosti sučelja simulirati valjan JSON neočekivane strukture i provjeriti prikazuje li se razumljiva pogreška bez uspostave nepotpune sesije. Ponovno procijeniti API10 ako Flask počne koristiti vanjski ili interni servis.

## Pravila za buduće izvještaje

| Status | Kada ga dodijeliti |
| --- | --- |
| PASS | Izvedena provjera zadovoljila je unaprijed postavljeni kriterij, uključujući očekivano stanje podataka. |
| FAIL | Dovršena provjera dokazala je odstupanje od kriterija. |
| N/A | U opsegu nema odgovarajuće funkcije ili toka podataka. Navesti razlog. |
| ERROR | Zbog pogreške okruženja, pripreme ili izvođenja nije moguće ocijeniti kriterij. |
| NOT TESTED | Provjera još nije izvedena ili kriterij još nije definiran. |

Za svaku provjeru bilježiti kategoriju, reviziju, vrijeme, okruženje, metodu i putanju, testnu ulogu, očekivanje, opažanje i status. Izostaviti lozinke, JWT-ove, ključeve i privatni sadržaj. Razlikovati provjere s privremenom bazom od provjera preko konfigurabilne adrese na VM-u. Sačuvati postojeću regresiju i njezine izvještaje neizmijenjenima.
