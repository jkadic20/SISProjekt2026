# Analiza primjenjivosti OWASP API Security Top 10 (2023)

Početna procjena aplikacije SISNotes prije sigurnosnog testiranja, revizija `570ca96`, 12. prosinca 2026. · [OWASP API Security Top 10](https://api-security.owasp.org/editions/2023/en/0x11-t10/)

Procjena se temelji na pregledu koda, konfiguracije i projektne dokumentacije; u toj fazi aplikacija i testovi nisu pokrenuti. Sedam kategorija izravno je primjenjivo, API6 uvjetno, a API7 i API10 nisu primjenjivi na pregledani Flask backend. Ovaj dokument opisuje kriterije i opseg, ne rezultate testova.

## Površina testiranja

Arhitektura i popis API operacija opisani su u [glavnom README-u](../README.md). Pregled obuhvaća 11 izričitih operacija na šest putanja, bez automatskih HEAD/OPTIONS i statičke rute. Flask koristi SQLite i JWT; korisničke uloge `user`, `vip_user` i `admin` imaju pristup isključivo vlastitim bilješkama, dok administrator dodatno upravlja računima.

## Kategorije i kriteriji

| OWASP 2023 | Primjenjivost | Kontrole i potencijalni rizik | Predmet provjere |
| --- | --- | --- | --- |
| [API1 – Broken Object Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/) | Da | Upiti filtriraju bilješke prema vlasniku; odvojene funkcije mogu imati nedosljedne provjere. | Pristup vlastitim bilješkama dopušten; tuđa ili nepostojeća bilješka vraća 404 bez promjene podataka, neovisno o ulozi. |
| [API2 – Broken Authentication](https://api-security.owasp.org/editions/2023/en/0xa2-broken-authentication/) | Da | Provjera lozinke, JWT HS256 (1 h, `sub`/`exp`) i postojanja računa. U kodu nema vidljivog ograničenja prijava ni opoziva pojedinačnog tokena. | Ispravna prijava, 401 za nevaljan/istekao token ili uklonjen račun, odjava i pravila ograničenja prijava. |
| [API3 – Broken Object Property Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa3-broken-object-property-level-authorization/) | Da | `valid_note` dopušta samo `title` i `content`; administratorski upiti biraju dopuštena polja. `SELECT *` za bilješke može izložiti buduće interne stupce. | Odbijanje dodatnih polja (400), očuvanost zapisa, točan skup izlaznih polja i odsutnost `password_hash`. |
| [API4 – Unrestricted Resource Consumption](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/) | Da | Postavljena granica zahtjeva 64 KiB; nema kvote bilješki ni straničenja popisa. | Zahtjevi ispod, na i iznad granice: očekivati 201 do granice i 413 iznad, bez upisa. Izmjeriti male popise; kvote i pragovi zahtijevaju dogovor. |
| [API5 – Broken Function Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa5-broken-function-level-authorization/) | Da | `admin_required` provjerava ulogu iz baze za tri administratorske operacije. | Bez prijave 401; `user` i `vip_user` 403; `admin` 200 za dopuštene operacije i 400 za brisanje vlastitog računa. |
| [API6 – Unrestricted Access to Sensitive Business Flows](https://api-security.owasp.org/editions/2023/en/0xa6-unrestricted-access-to-sensitive-business-flows/) | Uvjetno | Brisanje računa kaskadno briše bilješke. Niz dopuštenih brisanja može uzrokovati širi gubitak podataka. | Jedno brisanje uklanja samo odabrani račun i njegove bilješke; definirati zahtijeva li niz brisanja dodatnu kontrolu. |
| [API7 – Server Side Request Forgery](https://api-security.owasp.org/editions/2023/en/0xa7-server-side-request-forgery/) | Ne za Flask | Backend sprema korisnički tekst u bazu, ne dohvaća sadržaj s korisnički zadanih URL-ova. | Ručni pregled toka podataka; ponoviti ako se uvedu dohvat URL-ova, webhookovi ili slične funkcije. |
| [API8 – Security Misconfiguration](https://api-security.owasp.org/editions/2023/en/0xa8-security-misconfiguration/) | Da | Sigurnost ovisi o stvarnim mrežnim postavkama, DEBUG-u, HTTP/TLS-u i upravljanju JWT ključem. | Provjeriti odgovore 404/405, izolaciju VM-a, dostupnost servisa, izvor ključa i ovisnosti bez otkrivanja tajni. |
| [API9 – Improper Inventory Management](https://api-security.owasp.org/editions/2023/en/0xa9-improper-inventory-management/) | Da | Popis operacija održava se ručno, a VM može izvršavati različitu reviziju. | Usporediti dokumentirane metode i putanje s `app.url_map` te izdanje i konfiguraciju na VM-u. |
| [API10 – Unsafe Consumption of APIs](https://api-security.owasp.org/editions/2023/en/0xaa-unsafe-consumption-of-apis/) | Ne za Flask | Backend koristi lokalnu bazu i ne obrađuje odgovore drugih API-ja. Streamlit je klijent vlastitog API-ja. | Ručni pregled integracija; odvojeno se može provjeriti robusnost Streamlita pri neočekivanoj JSON strukturi. Ponovno procijeniti ako Flask uvede druge API-je. |

Izvori u projektu: [API operacije](../backend/app.py), [autentifikacija i autorizacija](../backend/auth.py), [baza](../backend/database/database.py), [shema baze](../backend/database/schema.sql) i [frontend](../frontend/index.py). Samo postojanje kontrole u kodu ne dokazuje njezinu učinkovitost.

## Provedene metodologije

- [Python testiranje](python_testiranje/README.md) – lokalne programske provjere i [analiza rezultata](python_testiranje/analiza_rezultata.md).
- [Postman testiranje](postman_testiranje/README.md) – HTTP zahtjevi prema pokrenutom API-ju.
- [ZAP testiranje](zap_testiranje/README.md) – aktivno i pasivno skeniranje.
