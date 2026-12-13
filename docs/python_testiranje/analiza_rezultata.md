# Analiza rezultata Python testiranja

[Prvi krug, 12. prosinca 2026.](rezultati/linux_20261212_172009_274553/SAZETAK.md) · [Povijesni commit izvještaja](https://github.com/jkadic20/SISProjekt2026/commit/b10f2c18d0d03c75e63286f1fe7ef55e34216ea4) · [Drugi krug, 13. prosinca 2026.](#rezultati-drugog-kruga) · [Zaključak](#zaključak)

## Rezultati prvog kruga

| Okruženje | Python | PASS | FAIL | ERROR | NOT TESTED | N/A |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ubuntu VM | 3.12.3 | 97 | 1 | 0 | 7 | 2 |
| Windows | 3.13.17 | 97 | 1 | 0 | 7 | 2 |

Oba izvođenja koristila su Flask 2.2.5, Werkzeug 2.2.3 i PyJWT 2.15.1. Od 98 izvedenih scenarija samo API4-03 nije zadovoljio kriterij. U provjerenim slučajevima potvrđeni su vlasništvo bilješki, autentifikacija, ograničenja polja i administratorskih ovlasti te usklađenost popisa API operacija. Pojedinačni ishodi dostupni su u izvornom izvještaju; Windows rezultati opisani su u prethodnoj dokumentaciji, ali zaseban Windows izvještaj nije priložen.

Broj prolazaka nije mjera ukupne sigurnosti: 72 scenarija pripadaju samo API1. Izolirani testovi ne obuhvaćaju stvarni mrežni poslužitelj, proxy ni opterećenje. API7 i API10 označeni su N/A prema [analizi primjenjivosti](../analiza_primjenjivosti_owasp.md).

## API4-03 – prekoračenje veličine zahtjeva

[Backend](../../backend/app.py#L14) postavlja `MAX_CONTENT_LENGTH` na 65 536 bajtova (64 KiB). [Test](../../tests/security/api4_resources.py) mjeri cijeli JSON u UTF-8 i provjerava odgovor i broj novih zapisa.

| Veličina JSON-a | Očekivanje | Opažanje u oba okruženja | Status |
| ---: | --- | --- | --- |
| 65 535 B | 201, jedan zapis | 201, jedan zapis | PASS |
| 65 536 B | 201, jedan zapis | 201, jedan zapis | PASS |
| 65 537 B | 413, bez upisa | 201, jedan zapis | FAIL |

[Izvorni API4 izvještaj](rezultati/linux_20261212_172009_274553/API4_RESOURCES_20261212_172015_909423_+0000.md) potvrđuje prihvaćanje i spremanje zahtjeva iznad granice. To može povećati potrošnju resursa; prekid dostupnosti nije ispitan. Isti problem zabilježen je u [Postman testiranju (V-08)](../postman_testiranje/README.md#pali-testovi).

**Preporuka:** provjeriti provedbu ograničenja u aplikaciji i poslužitelju. Razlika u ponašanju verzija Werkzeuga mogući je uzrok, ne potvrđeni zaključak (vidi [dokumentaciju](https://werkzeug.palletsprojects.com/en/stable/wrappers/#werkzeug.wrappers.Request.stream)). Nakon mitigacije ponoviti sva tri granična slučaja, uključujući stanje baze. Vidjeti [OWASP API4](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/).

## Naknadne provjere i otvorena pitanja prvog kruga

Od sedam stavki NOT TESTED dvije su naknadno ručno potvrđene u tadašnjem laboratoriju. Izvorni automatizirani sažetak ostaje neizmijenjen.

| Oznaka | Naknadni nalaz, 12. 12. 2026. |
| --- | --- |
| API8-04 | PASS u opsegu laboratorija: jedan Host-only adapter, VM `192.168.56.101`, bez zadane IPv4/IPv6 rute; Flask (5000) i Streamlit (8501) vratili su 200 s Windowsa. HTTP bez TLS-a ne jamči povjerljivost; prijava i bilješke preko mreže nisu obuhvaćeni. |
| API9-02 | PASS za tada uspoređene datoteke: Ubuntu HEAD `570ca96`, Windows `8eab56c`, skripte `60e5edb`. U prethodnoj dokumentaciji zabilježeno je podudaranje koda aplikacije, konfiguracije, README-a, ovisnosti i 11 prenesenih Python datoteka. |

Povijesni dokazi temelje se na zapisima i snimkama terminala opisanim u prethodnoj dokumentaciji. Zbirni SHA-256 tadašnjeg paketa skripti: `8b60bc1929ff3a4d9e3a9bdc9fd308ec9772a4a9f5e40f67e968df38c6d682ef`. Taj sažetak nije referenca za aktualni paket (skripte su naknadno razdvojene i prilagođene putanje). U trenutačnoj arhivi nedostaje `.streamlit/config.toml`, pa povijesna provjera ne potvrđuje aktualnu konfiguraciju VM-a.

Preostalih pet stavki zadržava status **NOT TESTED** u Python testiranju:

| Oznaka | Postojeći nalaz | Potrebna odluka ili dokaz |
| --- | --- | --- |
| API2-08 | U [prijavi](../../backend/app.py#L25) nema vidljive kontrole učestalosti. Postman je zasebno zabilježio neuspješnu provjeru V-01. | Definirati prag i sloj kontrole te provjeriti njegovo djelovanje. |
| API2-09 | [Odjava](../../frontend/index.py#L169) čisti sesiju klijenta, ali [backend](../../backend/auth.py#L17) ne opoziva token. | Dogovoriti trenutačni opoziv ili redovni istek JWT-a. |
| API4-05 | Popisi koriste `fetchall()` bez straničenja; nema kvote po korisniku. | Definirati kvotu i veličinu stranice, zatim provjeriti granice. |
| API6-02 | [Brisanje](../../backend/app.py#L187) zahtijeva administratora; nema posebnog pravila za niz brisanja. | Odlučiti je li potrebno dodatno odobrenje ili ograničenje. |
| API8-05 | Izolirane provjere odabira JWT ključa prošle su; novi Ubuntu proces učitao je neprazan `JWT_SECRET`. | Utvrditi izvor ključa za stvarno pokrenuti servis, prava pristupa i način zamjene. |

API8-05: na Windowsu je potvrđeno generiranje 32-bajtnog ključa kada varijabla nije postavljena ili je prazna, te preuzimanje zadane testne vrijednosti kada postoji. Ubuntu provjera `PYTHONPATH=backend python -B -c "import app; print(bool(app.os.getenv('JWT_SECRET')))"` vratila je `True`. Ona ne dokazuje izvor ključa niti stanje već pokrenutog procesa. Vrijednost ključa ne zapisuje se u izvještaj. Smjernice: [upravljanje tajnama](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) i [REST sigurnost](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html).

Za ponavljanje provjere okruženja koristiti `hostname -I`, `ip route`, `ip -6 route show default`, `ip route get 1.1.1.1` i `ss -ltn`. Za usporedbu izdanja koristiti `git rev-parse --short HEAD`, `git status --short` i `sha256sum tests/security/*.py | sha256sum` nad aktualnim paketom. Nije potrebno uključivati internet.

## Napomena o izvještajima

Izvorni Ubuntu izvještaji imaju oznake `API7_SCOPE` i `API10_SCOPE` jer su te kategorije tada dijelile `scope.py`. Aktualne skripte koriste `API7_SSRF` i `API10_UNSAFE_CONSUMPTION`; prethodna dokumentacija navodi da su se nakon razdvajanja na Windowsu podudarale tablice svih deset kategorija. Ova reorganizacija ne mijenja povijesne rezultate ni kriterije testova.

## Rezultati drugog kruga

Dana 13. prosinca 2026. na istom virtualnom stroju SIS-API-LAB (Ubuntu 24.04.5 LTS) ponovljene su provjere za SISNotes 2.0. U oba kruga korišten je Python 3.12.3. U drugom krugu korišteni su Flask 3.1.3, Werkzeug 3.1.9 i PyJWT 2.15.1.

Na VM je prenesena zasebna kopija projekta iz Git paketa. Prije izvođenja potvrđena je revizija `df9ad9c` i čisto radno stablo te kopije. Pet promijenjenih paketa instalirano je bez interneta u zasebnu mapu dostupnu projektnom Pythonu preko `PYTHONPATH`. Provjera `pip check` prošla je bez pogrešaka. Oba skupa koristila su Flaskov testni klijent i privremene SQLite baze.

| Skup provjera | PASS | FAIL | ERROR | NOT TESTED | N/A |
| --- | ---: | ---: | ---: | ---: | ---: |
| [API1–API10, prvi krug na Ubuntu VM-u](rezultati/linux_20261212_172009_274553/SAZETAK.md) | 97 | 1 | 0 | 7 | 2 |
| [API1–API10, drugi krug na Ubuntu VM-u](rezultati/linux_20261213_192253_945323/SAZETAK.md) | 98 | 0 | 0 | 9 | 0 |
| [D-01 i D-02, zasebne provjere na Ubuntu VM-u](rezultati/linux_20261213_192253_945323/ADDITIONAL_MITIGATIONS_20261213_192307_735853_+0000.md) | 2 | 0 | 0 | 0 | 0 |

U oba kruga izvorni skup sadrži 107 stavki, od kojih je izvršeno 98. Dvije dodatne provjere prikazane su zasebno kako bi usporedba obuhvatila iste scenarije.

### Ograničenje veličine zahtjeva

U [ponovljenoj provjeri API4](rezultati/linux_20261213_192253_945323/API4_RESOURCES_20261213_192304_211725_+0000.md) zahtjevi od 65 535 i 65 536 bajtova ponovno su dobili odgovor 201 i svaki je stvorio jednu bilješku. Kod zahtjeva od 65 537 bajtova (API4-03) ishod se promijenio. U prvom krugu aplikacija je vratila 201 i spremila bilješku. U drugom je vratila **413**, a broj zapisa u bazi ostao je **0**.

### Dodatne provjere

- **D-01 – opoziv JWT-a.** Nakon odjave pristup s opozvanim tokenom vratio je 401, a s drugim tokenom istog korisnika 200. Opoziv je ostao zabilježen u bazi i nakon ponovne inicijalizacije sheme.
- **D-02 – kvota bilješki.** Aplikacija je prihvatila stotu bilješku (201) i odbila sljedeću (409). Broj zapisa ostao je 100. Drugi korisnik mogao je dodati bilješku. Prvi korisnik mogao je urediti i obrisati postojeću bilješku te nakon brisanja dodati novu.

### Zašto je devet stavki označeno kao NOT TESTED

Sedam stavki iz prvog kruga zadržalo je tu oznaku u izvornom skupu. Dvije su dodatne stavke posljedica promjene koda backenda.

| Stavke | Tumačenje rezultata drugog kruga |
| --- | --- |
| API2-09, API4-05 | Zasebne provjere D-01 i D-02 potvrđuju opoziv tokena i kvotu. Straničenje ostaje izvan tih provjera. |
| API2-08, API6-02 | Python skup ne provjerava ograničenje učestalosti prijava ni ponavljanje administrativnih brisanja. |
| API8-04, API8-05, API9-02 | Automatizirani skup ne provjerava mrežu, ključ pokrenutog servisa ni usklađenost izdanja. Mreža i revizija provjerene su zasebno. Upravljanje ključem pokrenutog servisa ostaje neprovjereno. |
| API7, API10 | Skripte su otkrile razliku u odnosu na popis datoteka i SHA-256 sažetke u `REVIEWED_BACKEND` pa prethodna ocjena N/A nije automatski prenesena. |

Prije testiranja potvrđen je jedan aktivan Host-only adapter. VM je imao adresu `192.168.56.101`, bez zadane IPv4 ili IPv6 rute. Naredba `ip route get 1.1.1.1` prijavila je nedostupnu mrežu. Revizija testirane kopije na VM-u podudarala se s revizijom na Windowsu. Dostupnost servisa preko mreže nije provjeravana.

Pri ponovnom pregledu revizije `df9ad9c` utvrđeno je da Flask i dalje obrađuje podatke lokalno. Ograničenje prijava koristi memoriju procesa, a opoziv tokena i kvota koriste SQLite. Backend ne dohvaća sadržaj s korisnički zadanih URL-ova i ne koristi odgovore vanjskih API-ja. Ručna procjena za API7 i API10 stoga ostaje **N/A** za taj backend. Automatizirani izvještaj zadržava izvorne oznake **NOT TESTED**.

## Zaključak

U drugom krugu na Ubuntu VM-u prošlo je svih 98 izvršenih provjera iz izvornog skupa. API4-03, jedina provjera koja je pala u prvom krugu, sada prolazi. Aplikacija prihvaća zahtjev na granici od 64 KiB i odbija zahtjev veći za jedan bajt bez upisa u bazu. Obje dodatne provjere potvrdile su očekivano ponašanje nakon odjave i pri dosezanju kvote bilješki.

U [drugom krugu Postmana](../postman_testiranje/Postman_report_krug2.json) prošlo je svih 85 provjera, uključujući odbijanje prevelikog zahtjeva. [ZAP izvještaj drugog kruga](../zap_testiranje/ZAP_report_krug2.html) i dalje bilježi upozorenje na sadržaj u JSON odgovoru te upozorava na korištenje HTTP-a bez TLS-a. Sam povrat sadržaja u JSON-u ne potvrđuje izvršavanje skripte u pregledniku. Za ocjenu prikaza bilješki potrebna je zasebna provjera u Streamlitu.
