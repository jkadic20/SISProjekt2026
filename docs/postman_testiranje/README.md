## Sadržaj foldera

- `SISNotes_Postman_kolekcija.json` – Postman kolekcija sa svim zahtjevima i automatskim provjerama
- `postman_report_krug1.json` – izvještaj pokretanja koleksije u JSON formatu, za analizu

## Kolekcija

Postman kolekcija šalje zahtjeve na API koji je pokrenut na izoliranoj virtualki. Svaki zahtjev ima automatsku provjeru očekivanog odgovora, npr. "user2 čita bilješku korisnika user1 -> mora biti 404". Zeleni test znači da zaštita radi, a crveni da je pronađena ranjivost.

Kolekcija ima 8 foldera koji se pokreću redom. Folder 0 prijavljuje testne korisnike (user1, user2, admin) i sprema tokene, a folder 1 provjerava da svih 11 endpointa radi ispravno. Folderi 2–7 su sigurnosni testovi, svaki za jednu kategoriju OWASP API Security Top 10.

| Folder | Što provjerava | OWASP |
| --- | --- | --- |
| 0. Prijava | prijava testnih korisnika, spremanje tokena | – |
| 1. Funkcionalnost | svih 11 endpointa radi pri normalnom korištenju | – |
| 2. Autentifikacija | pristup bez tokena, s lažnim ili krivotvorenim tokenom, kriva lozinka, SQL injection u prijavi | API2 |
| 3. Autorizacija / BOLA | user2 i admin pokušavaju čitati, mijenjati i brisati bilješku korisnika user1; obični korisnici pokušavaju u admin dio | API1, API5 |
| 4. Provjera unosa | dodatna polja (`user_id`), krivi tipovi, nevaljan JSON, prevelik zahtjev, SQL injection u bilješci | API3, injection |
| 5. Izloženost podataka | odgovori ne sadrže hash lozinke ni detalje grešaka | API3 |
| 6. Rate limiting | 30 krivih prijava zaredom | API4 |
| 7. Sigurnosna zaglavlja | `X-Content-Type-Options`, `X-Frame-Options`/CSP, `Server`, `Cache-Control` | API8 |

## Pokretanje testova

1. Pokrenuti API aplikaciju na izoliranoj virtualki 
2. Otvoriti Postman 
3. Uvesti kolekciju `SISNotes_Postman_kolekcija.json` (*Import*)
4. U varijablama kolekcije (*Variables*) postaviti `rootUrl` i `baseUrl` na IP adresu virtualke
5. Pokrenuti foldere redom od 0 do 7 ili cijelu kolekciju odjednom (*Run*). Folder `0. Prijava` mora biti prvi jer sprema tokene koji vrijede 1 sat
6. Pregledati rezultate u kartici *Test Results* (pojedinačni zahtjevi) ili na ekranu rezultata pokretanja (*Run*)

## Rezultati

| Folder | Provjera | Prošlo | Palo |
| --- | ---: | ---: | ---: |
| 0. Prijava | 9 | 9 | 0 |
| 1. Funkcionalnost | 22 | 22 | 0 |
| 2. Autentifikacija | 10 | 10 | 0 |
| 3. Autorizacija / BOLA | 20 | 20 | 0 |
| 4. Provjera unosa | 12 | 11 | 1 |
| 5. Izloženost podataka | 6 | 6 | 0 |
| 6. Rate limiting | 1 | 0 | 1 |
| 7. Sigurnosna zaglavlja | 5 | 1 | 4 |
| **Ukupno** | **85** | **79** | **6** |

### Pali testovi

Od 85 provjera njih 6 je palo. Pali testovi su: 

**Prevelik zahtjev (V-08).** Test je poslao bilješku veličine 100 KB i očekivao odgovor 413 (Payload Too Large) jer je u kodu postavljen limit od 64 KB (`MAX_CONTENT_LENGTH`). Aplikacija je umjesto toga vratila 201 i spremila bilješku. 

**Brute force prijave (V-01).** Test je poslao 30 prijava s krivom lozinkom zaredom i očekivao da će barem jedna biti blokirana odgovorom 429 (Too Many Requests). Nijedna nije blokirana što znači da napadač može neograničeno pogađati lozinke.

**Nedostaje zaglavlje X-Content-Type-Options (V-02).** Odgovori ne sadrže zaglavlje `X-Content-Type-Options: nosniff` koje pregledniku zabranjuje da sam pogađa vrstu sadržaja.

**Nema zaštite od clickjackinga (V-03).** Odgovori ne sadrže ni `X-Frame-Options` ni `Content-Security-Policy` pa se sadržaj može učitati unutar tuđe stranice.

**Server otkriva verziju (V-04).** Zaglavlje `Server` u svakom odgovoru otkriva korištene alate i njihove verzije: `Werkzeug/2.2.3 Python/3.12.3`. Napadaču to olakšava traženje poznatih ranjivosti tih verzija.

**Nedostaje Cache-Control (V-05).** Odgovori ne sadrže zaglavlje `Cache-Control: no-store` pa preglednik ili proxy mogu spremiti odgovore s osobnim podacima korisnika.