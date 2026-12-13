# SISNotes – Postavljanje virtualnog testnog okruženja

## 1. Instalacija VirtualBoxa

- Preuzeti Oracle VirtualBox: https://www.virtualbox.org/wiki/Downloads
- Odabrati Windows hosts.
- Instalirati program sa zadanim postavkama.
- Preuzeti dostavljenu datoteku `SIS-API-LAB.ova`. (preuzimanje preko google drive poveznice https://drive.google.com/file/d/1fQM5Y8gTvqXke-KmQ1fdKBhtfB9g_vlT/view?usp=drive_link)

## 2. Uvoz virtualnog stroja

- Pokrenuti VirtualBox.
- Odabrati **File → Import Appliance** (ili Home → Import).
- Odabrati datoteku `SIS-API-LAB.ova`.
- Zadržati zadane postavke i odabrati **Finish**.

Preporučene postavke virtualnog stroja:

| Parametar | Vrijednost |
|---|---|
| RAM | 4096 MB |
| CPU | 2 jezgre |
| Virtualni disk | 30 GB |
| OS | Ubuntu Server 24.04 LTS |

## 3. Konfiguracija Host-only mreže

Otvoriti **File → Tools → Network Manager → Host-only Networks**.

Ako Host-only adapter ne postoji, kliknuti Create. Ako postoji, koristiti postojeći adapter ako ima odgovarajuće postavke.

Na kartici Adapter postaviti:

| Parametar | Vrijednost |
|---|---|
| Configure Adapter Manually | Uključeno |
| IPv4 Address | 192.168.56.1 |
| IPv4 Network Mask | 255.255.255.0 |

Na kartici DHCP Server postaviti:

| Parametar | Vrijednost |
|---|---|
| Enable Server | Uključeno |
| Server Address | 192.168.56.100 |
| Server Mask | 255.255.255.0 |
| Lower Address Bound | 192.168.56.101 |
| Upper Address Bound | 192.168.56.254 |

Kliknuti Apply.

## 4. Konfiguracija mreže virtualnog stroja

Otvoriti **SIS-API-LAB → Settings → Network**.

Za Adapter 1 postaviti:

| Parametar | Vrijednost |
|---|---|
| Enable Network Adapter | Uključeno |
| Attached to | Host-only Adapter |
| Name | VirtualBox Host-Only Ethernet Adapter |
| Promiscuous Mode | Deny |
| Cable Connected | Uključeno |

Svi ostali mrežni adapteri moraju biti isključeni.

Shared Clipboard, Drag and Drop i Shared Folders ostaviti isključene.

Na Windowsu provjeriti da su Internet Connection Sharing i Mobile hotspot isključeni te da nema mrežnog premošćivanja i IP Forwardinga između Host-only i fizičke mreže.

## 5. Pokretanje virtualnog stroja

Kliknuti Start i prijaviti se u Ubuntu.

- Korisničko ime: `jkadic`
- Lozinka: dostavljena zasebno

## 6. Provjera IP adrese i mrežne izolacije

Izvršiti naredbe:

`hostname -I`

`ip route`

`ip -6 route show default`

`ip route get 1.1.1.1`

Očekivana IP adresa pripada rasponu 192.168.56.101–192.168.56.254.

Ne smije postojati zadana IPv4 ni IPv6 ruta prema internetu. Posljednja naredba treba javiti da mreža nije dostupna.

Ako provjera izolacije ne uspije, ne pokretati aplikaciju.

## 7. Kreiranje početnog snapshota

Ugasiti Ubuntu naredbom:

`sudo poweroff`

U VirtualBoxu otvoriti Snapshots i odabrati Take Snapshot.

Naziv: `Baseline - Before security testing`

Ponovno pokrenuti virtualni stroj.

## 8. Pokretanje backenda

U Ubuntu terminalu izvršiti:

`cd ~/SISProjekt2026`

`source .venv/bin/activate`

`python backend/app.py`

Ostaviti terminal pokrenut. U verziji 2.0 ova naredba pokreće Waitress WSGI poslužitelj na portu 5000. Prije nadogradnje sačuvati snapshot i instalirati ažurirane ovisnosti iz `requirements.txt` bez ukidanja mrežne izolacije.

## 9. Pokretanje frontenda

Pritisnuti **Alt + F2** za otvaranje druge virtualne konzole i ponovno se prijaviti.

Izvršiti:

`cd ~/SISProjekt2026`

`source .venv/bin/activate`

`python -m streamlit run frontend/index.py`

Za prebacivanje između terminala koristiti Alt + F1 i Alt + F2.

Za zaustavljanje pojedinog procesa koristiti Ctrl + C.

## 10. Pristup aplikaciji

Na fizičkom računalu otvoriti sljedeće adrese, pri čemu 192.168.56.101 treba zamijeniti stvarnom IP adresom virtualnog stroja ako se razlikuje.

| Komponenta | URL |
|---|---|
| Frontend | http://192.168.56.101:8501 |
| Backend | http://192.168.56.101:5000 |
| Osnovni API URL | http://192.168.56.101:5000/api |

Postman i OWASP ZAP instalirati i koristiti na fizičkom računalu.

## Opis testnog okruženja

Aplikacija SISNotes izvršava se unutar Ubuntu virtualnog stroja koristeći Flask, Streamlit i SQLite. Virtualni stroj povezan je s fizičkim računalom preko privatne Host-only mreže, bez izravnog pristupa internetu.

IP adresa virtualnog stroja automatski se dodjeljuje pomoću DHCP-a. Svaki član tima ima vlastitu instancu aplikacije i vlastitu bazu podataka, što omogućuje neovisno sigurnosno testiranje.

Početni snapshot omogućuje vraćanje virtualnog stroja u stanje prije testiranja. Nije potrebno ponovno instalirati Python, biblioteke niti klonirati projekt.