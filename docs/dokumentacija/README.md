# SISNotes – vodič za projektni tim

**Sigurnost informacijskih sustava · Hands-On API Security Testing · 12. prosinca 2026.**

Provjerili smo kako SISNotes štiti privatne bilješke, kako razlikuje obične korisnike od administratora i kako ograničava potrošnju resursa. Projekt smo organizirali prema [OWASP API Security Top 10 – 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10/).

**Glavni rezultat.** Od 98 izvedenih scenarija 97 je prošlo. U jednom slučaju aplikacija je spremila bilješku iako je zahtjev premašio zadanu granicu veličine. Taj smo rezultat dobili na Windowsu i u Ubuntu virtualnom stroju. U provjerenim slučajevima korisnici su mogli pristupati samo vlastitim bilješkama, uključujući administratora.

[Početna OWASP analiza](owasp_api_top_10_2023.md) · [Upute za pokretanje](sigurnosni_testovi.md) · [Izvorni rezultati iz Ubuntua](../sigurnosni_izvjestaji/linux_20261212_172009_274553/SAZETAK.md) · [Analiza i preporuke](analiza_rezultata.md)

## 1. Kako aplikacija radi

Korisnik u sučelju Streamlit upisuje podatke za prijavu. Flask provjerava prijavu i izdaje JWT, potpisani token koji vrijedi jedan sat. Sučelje ga zatim šalje uz zahtjeve za privatne podatke. Flask provjerava token, iz baze SQLite dohvaća korisnika i njegovu trenutačnu ulogu te odlučuje smije li izvršiti traženu radnju.

Uloge `user` i `vip_user` imaju iste ovlasti. Administrator može upravljati korisničkim računima, ali i dalje smije čitati i mijenjati samo svoje bilješke. Brisanje korisničkog računa uklanja i njegove bilješke.

Primjerice, ako Ana i Ivo imaju ulogu `user`, Ana smije otvoriti **svoju** bilješku. Za Ivinu bilješku aplikacija treba vratiti istu poruku kao za nepostojeću. To je provjera vlasništva (API1). Pitanje smije li Ana uopće otvoriti administraciju pripada provjeri ovlasti za pojedinu funkciju (API5). Koja polja smije promijeniti na vlastitoj bilješci provjerava API3.

## 2. Kako smo došli do rezultata

1. **Pregledali smo projekt.** Usporedili smo kod aplikacije, shemu baze, dokumentaciju i postojeće regresijske testove. Pronašli smo 11 izričito definiranih operacija na šest putanja. Za svaku OWASP kategoriju zapisali smo [obrazloženje primjenjivosti](owasp_api_top_10_2023.md).
2. **Odredili smo očekivanja.** Za svaki scenarij unaprijed smo odredili dopuštenu radnju, očekivani odgovor i, gdje je primjenjivo, očekivano stanje baze. Tako možemo otkriti i slučaj u kojem odgovor izgleda ispravno, a podaci su se ipak promijenili.
3. **Pripremili smo izolirane testove.** Za provjere aplikacije koristili smo Flaskov testni klijent, privremene SQLite baze, testne račune i zasebne ključeve. Python poziva aplikaciju unutar procesa. Testovi ne ovise o pokrenutom web-poslužitelju. Izvorni kod aplikacije, radna baza i [postojeća regresija](../../tests/run_regression.py) ostali su neizmijenjeni.
4. **Pokrenuli smo provjere na Windowsu.** Skripte smo razvili u VS Codeu i pokrenuli zajednički. Svaka kategorija dobila je svoj Markdown izvještaj, a zbirni dokument povezao je svih deset.
5. **Ponovili smo postupak u Ubuntuu.** Laboratorijski virtualni stroj koristi privatnu mrežu Host-only bez pristupa internetu. Skripte iz revizije `60e5edb` prenijeli smo ZIP-om s Windowsa, pokrenuli ih u VM-u i vratili izvještaje istim putem. Na GitHub smo spremili [izvorne Ubuntu izvještaje](https://github.com/jkadic20/SISProjekt2026/commit/b10f2c18d0d03c75e63286f1fe7ef55e34216ea4). Rezultati pojedinačnih scenarija podudarali su se na oba sustava.
6. **Zasebno smo provjerili okruženje.** Pregledali smo mrežne rute i postavke VirtualBoxa te s Windowsa provjerili dostupnost pokrenutog Flaska i Streamlita. Usporedili smo kod aplikacije i kontrolne sažetke prenesenih skripti. Te smo dokaze zapisali u [naknadnu analizu](analiza_rezultata.md) kako bi izvorni izvještaji ostali sačuvani.

## 3. Kako čitati izvještaje

| Status | Što znači | Broj u izvornom Ubuntu izvještaju |
| --- | --- | ---: |
| **PASS** | Opaženo ponašanje odgovara očekivanju. | 97 |
| **FAIL** | Provjera je dovršena i utvrđeno je odstupanje. | 1 |
| **ERROR** | Tehnička pogreška onemogućila je ocjenu. | 0 |
| **NOT TESTED** | Nedostaje provjera, dokaz ili dogovoreni kriterij. | 7 |
| **N/A** | Pregledani backend nema funkcionalnost na koju se kategorija odnosi. | 2 |

Broj 98 dobivamo zbrajanjem 97 rezultata PASS i jednog FAIL. Sedam otvorenih provjera i dvije procjene primjenjivosti vodimo zasebno. Jedan scenarij može obuhvatiti više HTTP zahtjeva. Čak 72 scenarija odnose se na vlasništvo bilješki, pa udio prolazaka ne govori koliki je postotak aplikacije siguran.

**Zašto je HTTP 404 ponekad PASS, a HTTP 201 FAIL?** Kad Ana zatraži Ivinu bilješku, očekujemo 404 i nepromijenjene podatke. Takav rezultat prolazi. Kad zahtjev premaši dopuštenu veličinu, očekujemo odbijanje bez upisa. Uspješno spremanje u tom slučaju znači da provjera pada.

## 4. Što je pokazala svaka kategorija

Poveznice u prvom stupcu otvaraju današnje skripte. Brojevi u zadnjem stupcu potječu iz izvornog automatiziranog izvještaja.

| Kategorija | Što smo utvrdili | Izvorni rezultat |
| --- | --- | --- |
| [API1 – vlasništvo](../../tests/security/api1_bola.py) | Četiri računa pokrivaju tri uloge. Provjerili smo pristup vlastitim bilješkama, izolaciju tuđih podataka i stanje baze nakon odbijanja. | 72 PASS |
| [API2 – autentifikacija](../../tests/security/api2_auth.py) | Potvrđeni su prijava, istek tokena, odbijanje pristupa nakon uklanjanja računa i simulirano čišćenje sesije u sučelju. | 7 PASS, 2 NOT TESTED |
| [API3 – polja objekata](../../tests/security/api3_properties.py) | Za izmjenu bilješke dopušteni su naslov i sadržaj. Provjereni odgovori o računima sadrže očekivana polja bez sažetka lozinke. | 5 PASS |
| [API4 – potrošnja resursa](../../tests/security/api4_resources.py) | Provjerili smo granicu veličine zahtjeva i izmjerili odgovore za male zbirke. Jedan zahtjev iznad granice prihvaćen je i spremljen. | 3 PASS, 1 FAIL, 1 NOT TESTED |
| [API5 – ovlasti za funkcije](../../tests/security/api5_roles.py) | Administratorske operacije bile su ograničene na administratora. Administrator nije mogao obrisati vlastiti račun. | 5 PASS |
| [API6 – osjetljivi poslovni procesi](../../tests/security/api6_flow.py) | Jedno dopušteno brisanje uklonilo je samo odabrani račun i njegove bilješke. Pravilo za ponovljena brisanja ostaje otvoreno. | 1 PASS, 1 NOT TESTED |
| [API7 – SSRF](../../tests/security/api7_ssrf.py) | Flask sprema tekst bilješke bez dohvaćanja sadržaja s adresa koje korisnik upiše. | N/A |
| [API8 – konfiguracija](../../tests/security/api8_config.py) | U testiranoj aplikaciji DEBUG je isključen. Odgovori 404 i 405 nisu sadržavali provjeravane interne detalje. | 3 PASS, 2 NOT TESTED |
| [API9 – popis operacija](../../tests/security/api9_inventory.py) | Svih 11 dokumentiranih kombinacija metode i putanje podudara se s Flaskovim registrom. | 1 PASS, 1 NOT TESTED |
| [API10 – korištenje drugih API-ja](../../tests/security/api10_unsafe_consumption.py) | Flask čita lokalnu bazu. Streamlit koristi naš API, a Flask ne preuzima podatke od drugih API-ja. | N/A |

**Zašto API7 i API10 imaju skripte ako su N/A?** Odluku smo donijeli ručnim pregledom koda. Obje skripte provjeravaju je li skup pregledanih Python datoteka backenda i njihov sadržaj ostao isti. Ako se promijene, rezultat postaje NOT TESTED do novog pregleda. Puka podudarnost datoteka ne predstavlja samostalni sigurnosni test.

## 5. Glavni nalaz i zaključak

U [izvještaju API4](../sigurnosni_izvjestaji/linux_20261212_172009_274553/API4_RESOURCES_20261212_172015_909423_+0000.md) usporedili smo tri slučaja oko konfigurirane granice od 64 KiB za cijelo tijelo zahtjeva.

| Veličina JSON-a | Očekivanje | Rezultat na oba sustava |
| --- | --- | --- |
| 65 535 bajtova | HTTP 201 i jedan zapis | PASS |
| 65 536 bajtova | HTTP 201 i jedan zapis | PASS |
| 65 537 bajtova | HTTP 413 i nijedan zapis | **FAIL** – HTTP 201 i jedan zapis |

**Prvi prioritet je provjeriti provedbu ograničenja veličine zahtjeva.** Test je potvrdio odstupanje u Flaskovu testnom klijentu. Nismo mjerili prekid dostupnosti niti utvrdili točan uzrok. Nakon eventualne odobrene izmjene treba ponoviti ista tri slučaja i usporediti i odgovor i stanje baze.

### Zašto je sada otvoreno pet provjera?

U izvornom sažetku ostaje sedam stavki NOT TESTED. Naknadno smo za dvije prikupili dodatne dokaze.

- **API8-04 – PASS u opsegu laboratorija.** VM je imao samo Host-only adapter i nije imao zadanu IPv4 ni IPv6 rutu. Početne stranice obaju servisa bile su dostupne s Windowsa. Korišten je HTTP bez TLS-a, pa mrežna izolacija sama ne jamči povjerljivost prijenosa.
- **API9-02 – PASS za uspoređene datoteke.** Git u VM-u prikazivao je stariju reviziju jer su skripte prenesene ZIP-om. Usporedba praćenog koda aplikacije i zbirnog SHA-256 sažetka svih 11 tadašnjih Python datoteka iz paketa potvrdila je podudarnost pregledanog sadržaja.

Preostalih **pet** stavki traži dodatne dokaze ili odluke tima.

| Oznaka | Pitanje koje treba razriješiti |
| --- | --- |
| API2-08 | Gdje se ograničava učestalost prijava i koje pravilo vrijedi za laboratorij? |
| API2-09 | Mora li odjava odmah poništiti JWT na poslužitelju ili je dogovoren redovni istek? |
| API4-05 | Kolika je kvota po korisniku i koliko zapisa smije sadržavati jedna stranica popisa? |
| API6-02 | Zahtijevaju li uzastopna brisanja računa dodatno odobrenje? |
| API8-05 | Kako pokrenuti servis dobiva i mijenja JWT ključ i tko mu ima pristup? U novom procesu potvrdili smo samo da je vrijednost postavljena. |

## 6. Kako ponoviti provjere

Iz korijena projekta, uz aktivirano projektno virtualno okruženje, pokrenite sve kategorije jednom naredbom.

```bash
python -B tests/security/run_all.py
```

[run_all.py](../../tests/security/run_all.py) pokreće skripte redom i na kraju ispisuje putanju do novog dokumenta `SAZETAK.md`. U istoj mapi nalazi se deset izvještaja. Izlazni kod `1` uz dovršen sažetak znači da postoji FAIL, a `2` označava pogrešku izvođenja. [lab.py](../../tests/security/lab.py) sadrži zajedničke funkcije za pripremu testova, provjeru primjenjivosti i izvještavanje.

**Napomena o nazivima.** U izvornoj verziji iz Ubuntua API7 i API10 dijelili su `scope.py`. Zato raniji izvještaji nose oznake `API7_SCOPE` i `API10_SCOPE`. Sada svaka kategorija ima svoju skriptu, ukupno deset uz dvije zajedničke datoteke. Novi izvještaji nose oznake `API7_SSRF` i `API10_UNSAFE_CONSUMPTION`. Nakon razdvajanja smo na Windowsu ponovili cijeli skup i usporedili svih deset tablica s izvornim Ubuntu rezultatima. Sve su se podudarale. Za novo izvođenje treba prenijeti cijelu aktualnu mapu Python skripti, a pri usporedbi koristiti sažetak aktualnog paketa.
