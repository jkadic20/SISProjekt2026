## Sadržaj foldera

- `zap_report_krug1.html` – ZAP izvještaj (otvoriti u pregledniku)
- `zap_report_krug1.json` – ZAP izvještaj u JSON formatu, za analizu


## Pokretanje skena

1. ZAP je pokrenut na fizičkom računalu kao proxy (`127.0.0.1:8080`)
2. Postman je usmjeren kroz ZAP proxy i pokrenuti su folderi s prijavom i funkcionalnim zahtjevima kako bi ZAP upoznao svih 12 endpointa s tokenima i ispravnim tijelima zahtjeva
3. Pasivni sken radio je automatski za vrijeme prometa
4. Nad `http://192.168.56.101:5000` je pokrenut aktivni sken, ZAP je u svaki parametar slao napadačke unose (SQL injection, XSS, path traversal itd.)
5. Izvezeni su HTML i JSON izvještaj

## Rezultati

ZAP je pronašao 6 upozorenja, od toga su 3 niskog rizika i 3 informativna.

**Cross Site Scripting Weakness (Persistent in JSON Response)** – rizik Low. ZAP je u naslov i sadržaj bilješke upisao `<script>alert(1);</script>`, a API je taj unos spremio i vratio u popisu bilješki (`GET /api/notes`)

**Server Leaks Version Information via "Server"** – rizik Low. Svaki odgovor u zaglavlju `Server` otkriva korištene alate i verzije: `Werkzeug/2.2.3 Python/3.12.3`.

**X-Content-Type-Options Header Missing** – rizik Low. Zaglavlje `X-Content-Type-Options: nosniff` nedostaje na svim odgovorima.

**Authentication Request Identified** – informativno. ZAP je prepoznao `POST /api/login` kao zahtjev za prijavu. Nije ranjivost.

**Session Management Response Identified** – informativno. ZAP je prepoznao token u odgovoru prijave. Nije ranjivost.

**User Agent Fuzzer** – informativno. ZAP je slao zahtjeve kao da dolaze iz različitih preglednika i nije uočio razliku u odgovorima. Nije ranjivost.

Aktivni sken nije pronašao nijedan nalaz visokog ni srednjeg rizika što potvrđuje da je provjera unosa na backendu dobro napravljena (parametrizirani SQL upiti, validacija polja). 