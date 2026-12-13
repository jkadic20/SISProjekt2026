# SISProjekt2026
Hands-On API Security Testing

# Podjela projekta
Projekt je podijeljen na 2 faze. Prva faza se sastoji od implementacija prve verzije aplikacije i prvotnog testiranje. U drugoj fazi se implementiraju mitigacije detektiranih slabosti/ranjivosti u sklopu nove verzije aplikacije te ponovljeno testiranje i analiza. 

# Postavljanje okruženja
Potrebno je kreirati venv s naredbom

Windows
`py -3.13 -m venv .venv`

Linux/macOS
`python3.12 -m venv .venv`

# Pokretanje okruženja
Za PowerShell
`.venv\Scripts\Activate.ps1`

Za CMD
`.\.venv\Scripts\activate.bat`

Za Git Bash
`source .venv/Scripts/activate`

Linux/macOS
`source .venv/bin/activate`

# Preuzimanje biblioteka
Windows
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`

Linux/macOS
`python -m pip install -r requirements.txt`

# Ekstenzije
Projekt je kreiran u Visual Studio Code-u.
Radi lakšeg pregleda baze može se preuzeti ekstenzija SQLite Viewer 

# Seedanje baze
`python backend/database/seed.py`

# Pokretanje backend-a
`python backend/app.py`

- Flask app: http://127.0.0.1:5000

# Pokretanje frontenda
U drugom terminalu aktiviraj isto virtualno okruženje i pokreni:

`python -m streamlit run frontend/index.py`

- Streamlit: http://localhost:8501

# Testni korisnici
Struktura zapisa
username, password, role

user1, User1Test123!, user
user2, User2Test123!, vip_user
admin, AdminTest123!, admin

# API
Metoda | endpoint | JSON body

GET | `/` | -
POST | `/api/login` | username, password
GET | `/api/notes` | -
GET | `/api/notes/{id}` | -
POST | `/api/notes` | title, content
PUT | `/api/notes/{id}` | title, content
PATCH | `/api/notes/{id}` | title i/ili content 
DELETE | `/api/notes/{id}` | -
GET | `/api/admin/users` | -
GET | `/api/admin/users/{id}` | -
DELETE | `/api/admin/users/{id}` | -

Osim prijave i root endpoint-a, svi API endpointovi traže zaglavlje `Authorization: Bearer <token>`.
Token vrijedi jedan sat. Administrator ima pristup upravljanju korisnicima,
ali može uređivati samo vlastite bilješke i ne može obrisati vlastiti račun.
Brisanje korisnika briše i njegove bilješke (ON DELETE CASCADE).
Uloga vip_user zasad ima iste ovlasti kao user.

# Konfiguracija
Po potrebi u `.env` postavi `JWT_SECRET` na vlastiti nasumični tajni ključ
(npr. generiraj ga naredbom `python -c "import secrets; print(secrets.token_hex(32))"`).
Bez postavljenog ključa koristi se nasumični ključ za svaki proces, pa ponovno
pokretanje backenda poništava prethodne tokene. 
*Ne objavljuj tajni ključ na GitHubu.
Za pristup Flasku iz izolirane VM mreže postavi `FLASK_HOST=0.0.0.0`.
Ako je frontend na drugom računalu, prilagodi `API_BASE_URL` u njegovu `.env`.

## Sigurnosno testiranje

Za pokretanje Python sigurnosnih testova aktiviraj virtualno okruženje i iz korijena projekta pokreni:

```bash
python -B tests/security/run_all.py
```

- [Analiza primjenjivosti OWASP API Top 10](docs/analiza_primjenjivosti_owasp.md)
- [Python testiranje](docs/python_testiranje/README.md)
- [Postman testiranje](docs/postman_testiranje/README.md)
- [ZAP testiranje](docs/zap_testiranje/README.md)

