# SISNotes – analiza rezultata sigurnosnog testiranja

**Hands-On API Security Testing · 12. prosinca 2026.**

Od 98 automatiziranih scenarija 97 je zadovoljilo očekivanja. U jednom je slučaju aplikacija prihvatila i spremila bilješku iako je tijelo zahtjeva premašilo konfiguriranu granicu. Isti se rezultat pojavio u oba lokalna okruženja. Naknadne provjere potvrdile su mrežne postavke i dostupnost servisa prema laboratorijskim uputama (API8-04) te usklađenost izdanja (API9-02). Pet provjera ostaje otvoreno. Dvije kategorije nisu primjenjive na pregledani Flask backend.

## Dokazi i opseg

Polazište je [sažetak izvođenja u Ubuntuu](../sigurnosni_izvjestaji/linux_20261212_172009_274553/SAZETAK.md) s deset povezanih izvještaja, pohranjen u [commitu b10f2c1](https://github.com/jkadic20/SISProjekt2026/commit/b10f2c18d0d03c75e63286f1fe7ef55e34216ea4). Način pokretanja opisan je u [uputama za testiranje](sigurnosni_testovi.md).

| Okruženje | Python | PASS | FAIL | ERROR | NOT TESTED | N/A |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ubuntu VM | 3.12.3 | 97 | 1 | 0 | 7 | 2 |
| Windows | 3.13.17 | 97 | 1 | 0 | 7 | 2 |

U oba su izvođenja korišteni Flask 2.2.5, Werkzeug 2.2.3 i PyJWT 2.15.1. Testovi koriste Flaskov testni klijent unutar procesa i privremene SQLite baze. Rezultati opisuju ponašanje aplikacije u tim uvjetima. Mrežni poslužitelj, posrednički poslužitelj i stvarno opterećenje nisu obuhvaćeni.

Broj prolazaka ovisi o broju scenarija po kategoriji. Primjerice, 72 slučaja pripadaju samo provjeri vlasništva u API1. Iz udjela prolazaka ne može se izračunati ukupna sigurnost aplikacije. API7 i API10 imaju oznaku N/A na temelju [analize primjenjivosti](owasp_api_top_10_2023.md) i provjere da se pregledane Python datoteke backenda nisu promijenile.

## API4-03 – ograničenje veličine zahtjeva

[Postavka u aplikaciji](../../backend/app.py#L14) određuje granicu od 64 KiB za tijelo zahtjeva. [Test](../../tests/security/api4_resources.py) mjeri veličinu cijelog JSON-a u bajtovima nakon UTF-8 kodiranja. Uz HTTP odgovor provjerava i broj zapisa u zasebnoj, početno praznoj tablici bilješki za svaki slučaj.

| Scenarij | Očekivanje | Opažanje u oba okruženja | Status |
| --- | --- | --- | --- |
| API4-01 · ispod granice | HTTP 201, jedan zapis | HTTP 201, jedan zapis | PASS |
| API4-02 · na granici | HTTP 201, jedan zapis | HTTP 201, jedan zapis | PASS |
| API4-03 · iznad granice | HTTP 413, bez upisa | HTTP 201, jedan zapis | FAIL |

**Značenje nalaza.** [Izvještaj API4](../sigurnosni_izvjestaji/linux_20261212_172009_274553/API4_RESOURCES_20261212_172015_909423_+0000.md) pokazuje da je prekoračenje dovelo do trajnog upisa unutar testne baze. Prihvaćanje većih zahtjeva može povećati potrošnju resursa. Izvedenim provjerama nije utvrđen prekid dostupnosti ni njegova vjerojatnost.

**Moguće objašnjenje.** [Dokumentacija Werkzeuga](https://werkzeug.palletsprojects.com/en/stable/wrappers/#werkzeug.wrappers.Request.stream) navodi promjenu načina provjere ograničenja pri čitanju zahtjeva od verzije 2.3. Oba izvođenja koristila su 2.2.3. Razlika u ponašanju verzija vrijedi provjere, no uzrok nije izoliran kontroliranom usporedbom.

**Preporuka.** U zasebnoj fazi održavanja provjeriti provedbu ograničenja na aplikacijskoj i poslužiteljskoj razini u skladu s [preporukama OWASP API4:2023](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/#how-to-prevent). Zadržati postojeće kriterije za sva tri granična slučaja. Nakon eventualne odobrene izmjene usporediti i HTTP odgovore i stanje baze. Izvorni rezultati ostaju sačuvani.

## Pet otvorenih provjera

Izvorni automatizirani izvještaj sadrži sedam stavki **NOT TESTED**. Naknadne provjere API8-04 i API9-02 imaju status **PASS** u opsegu opisanom u nastavku. Za sljedećih pet stavki još nedostaju podaci ili kriteriji.

| Oznaka | Što već znamo | Što je potrebno za ocjenu |
| --- | --- | --- |
| API8-05 | Tri lokalne podprovjere odabira ključa prošle su. Novi proces u Ubuntu VM-u učitao je neprazan `JWT_SECRET`. | Potvrditi izvor ključa za pokrenuti servis i način upravljanja njime bez prikaza vrijednosti. |
| API2-08 | [Prijava](../../backend/app.py#L25) provjerava vjerodajnice. U kodu nema brojača pokušaja ni vremenskog ograničenja njihove učestalosti. | Utvrditi postoji li vanjska kontrola i kako glasi pravilo ograničenja za laboratorij. |
| API2-09 | [Odjava](../../frontend/index.py#L169) čisti sesiju sučelja. [Backend](../../backend/auth.py#L17) provjerava valjanost JWT-a i postojanje računa. Odjava ne pokreće opoziv na poslužitelju. | Odrediti mora li odjava odmah opozvati JWT ili je prihvatljiv redovan istek nakon jednog sata. |
| API4-05 | [Popis bilješki](../../backend/app.py#L72) i [popis korisnika](../../backend/app.py#L165) koriste `fetchall()` bez straničenja. U [stvaranju bilješki](../../backend/app.py#L90) nema kvote po korisniku. | Odrediti najveću dopuštenu količinu spremljenih podataka i broj stavki po stranici. Mjerenje malih popisa ne određuje prihvatljiv prag. |
| API6-02 | [Sučelje](../../frontend/index.py#L153) traži potvrdu za jednu radnju. [Backend](../../backend/app.py#L187) provjerava ulogu i zabranjuje brisanje vlastitog računa. Za ponavljanje nema posebne provjere u kodu. | Dogovoriti smatra li se niz brisanja osjetljivim procesom i koje bi dodatno odobrenje ili ograničenje bilo obvezno. |

Pregled koda pokazuje koje kontrole aplikacija provodi. Za API2-08, API2-09, API4-05 i API6-02 dokumentacija ne propisuje mjerljive kriterije za ocjenu svih traženih svojstava. Nalaze treba zadržati kao otvorena pitanja pri definiranju zahtjeva. Ponovno pokretanje istog skupa testova ne bi razriješilo ta pitanja.

### API8-05 – dopunska provjera odabira JWT ključa

Na Windowsu je 12. prosinca 2026. izolirano provjerena [inicijalizacija aplikacije](../../backend/app.py#L11). Učitavanje stvarne datoteke `.env` privremeno je isključeno u testnom procesu. Za treći slučaj korištena je nasumično generirana testna vrijednost. Aplikacija nije pokretala mrežni poslužitelj.

| Ulaz pri inicijalizaciji | Opažanje | Status podprovjere |
| --- | --- | --- |
| Varijabla nije postavljena | Dvije inicijalizacije dale su različite ključeve od 32 bajta. | PASS |
| Prazna varijabla | Aplikacija je generirala ključ od 32 bajta. | PASS |
| Postavljena testna vrijednost | Aplikacija je preuzela zadanu vrijednost. | PASS |

Git ignorira `.env` i `backend/.env`. U pregledanoj reviziji nema praćene datoteke s nastavkom `.env`. Podprovjere opisuju odabir ključa pri pokretanju i ne ulaze u zbroj automatiziranih rezultata.

U Ubuntu VM-u 12. prosinca 2026. iz korijena projekta s aktivnim virtualnim okruženjem izvršena je sljedeća naredba.

```bash
PYTHONPATH=backend python -B -c "import app; print(bool(app.os.getenv('JWT_SECRET')))"
```

**PASS za prisutnost konfiguriranog ključa u novom procesu.** Na snimci Ubuntu terminala naredba je vratila `True`. Nakon učitavanja konfiguracije aplikacija je imala neprazan `JWT_SECRET` iz okruženja ili datoteke `.env`. Vrijednost ključa nije ispisana.

**API8-05 ostaje otvoren.** Provjera ne razlikuje ta dva izvora i ne utvrđuje konfiguraciju ranije pokrenutog Flask procesa. Za cjelovitu ocjenu treba dokumentirati kako servis dobiva ključ, tko mu ima pristup i kako se ključ mijenja. U izvještaj ne unositi vrijednost ključa.

## Naknadna provjera VM-a, 12. prosinca 2026.

### API8-04 – mrežna izolacija i dostupnost servisa

**PASS prema kriterijima laboratorija.** VM koristi Host-only mrežu, ima očekivanu adresu i nema zadane rute u pregledanim tablicama. Oba su servisa dostupna s Windows računala preko HTTP-a na adresama predviđenim uputama za SIS-API-LAB.

Izvori su snimke Ubuntu terminala i postavke stroja SIS-API-LAB u VirtualBoxu. VirtualBox prikazuje jedan spojen Host-only adapter. Ostali su isključeni.

| Provjera | Zabilježeno opažanje | Status dijela provjere |
| --- | --- | --- |
| Adresa VM-a | `hostname -I` prikazuje `192.168.56.101`, unutar propisanog raspona. | PASS |
| IPv4 usmjeravanje | `ip route` prikazuje samo `192.168.56.0/24` preko `enp0s3`, bez zadane rute. | PASS |
| Ruta prema vanjskoj IPv4 adresi | `ip route get 1.1.1.1` vraća `RTNETLINK answers: Network is unreachable`, što odgovara očekivanoj izolaciji. | PASS |
| Zadana IPv6 ruta | Na snimci terminala oba poziva `ip -6 route show default` završavaju bez ispisa. U pregledanoj tablici nema zadane IPv6 rute. | PASS |

Ove se podprovjere ne pribrajaju izvornim automatiziranim rezultatima. Provjere ruta zadovoljavaju kriterije laboratorija.

**Backend – PASS za dostupnost unutar laboratorija.** Na snimci naredbe `ss -ltn` vidi se `0.0.0.0:5000`. Proces sluša na svim lokalnim IPv4 adresama VM-a. S Windows računala je `GET http://192.168.56.101:5000/` vratio HTTP 200 s očekivanom porukom `SISProjekt pokrenut`. Time je potvrđen pristup SISNotesu preko privatne mreže. Samo vezanje za sve IPv4 adrese ne dokazuje dostupnost s interneta.

**Frontend – PASS za dostupnost unutar laboratorija.** [Postavke Streamlita](../../.streamlit/config.toml) predviđaju `0.0.0.0:8501`. Nakon pokretanja sučelja zahtjev `GET http://192.168.56.101:8501/` s Windows računala vratio je HTTP 200 i HTML stranicu s oznakom Streamlit. Istodobno je ponovljena provjera backenda vratila HTTP 200 s očekivanom porukom.

**Prijenos podataka.** Oba zahtjeva prošla su preko HTTP-a bez TLS-a i bez slanja korisničkih podataka. Host-only mreža ograničava doseg prometa, ali ga sama ne šifrira. Ocjena se odnosi na dostupnost u izoliranom laboratoriju. Prijava kroz preglednik i rad s bilješkama preko mreže nisu obuhvaćeni ovom provjerom.

### API9-02 – usporedba izdanja

Ubuntu prikazuje Git HEAD `570ca96`, a Windows je pri izvornom testiranju zabilježio `8eab56c`. Usporedba tih revizija i revizije skripti `60e5edb` pokazuje jednak sadržaj mapa `backend/`, `frontend/`, `.streamlit/` i datoteka `README.md` i `requirements.txt`. Na VM-u `git status --short` prikazuje samo nepraćene stavke u `docs/` i `tests/security/`. Takav se prikaz očekuje nakon prijenosa ZIP-om.

**PASS za uspoređeni kod aplikacije i testne skripte.** Na Windowsu je svih 11 Python datoteka u arhivi uspoređeno s revizijom `60e5edb` uz ujednačavanje prijeloma redaka. Za usporedbu s VM-om izračunat je zbirni SHA-256 iz izvornih bajtova i relativnih putanja datoteka u ZIP-u. Ispis naredbe `sha256sum tests/security/*.py | sha256sum` na snimci iz Ubuntua podudara se s izračunom na Windowsu.

Zajednički SHA-256 iznosi `8b60bc1929ff3a4d9e3a9bdc9fd308ec9772a4a9f5e40f67e968df38c6d682ef`. Provjera se odnosi na stanje datoteka u trenutku usporedbe. Konfiguracija pokrenutih servisa provjerava se zasebno u API8.

## Naredbe za ponavljanje provjere

U Ubuntu terminalu iz korijena projekta izvršiti svaku naredbu zasebno. Naredbe za prikaz ruta čitaju lokalnu tablicu usmjeravanja. Nije potrebno uključivati internet.

```bash
cd ~/SISProjekt2026
hostname -I
ip route
ip -6 route show default
ip route get 1.1.1.1
ss -ltn
git rev-parse --short HEAD
git status --short --untracked-files=all -- backend frontend .streamlit README.md requirements.txt tests/security
sha256sum tests/security/*.py | sha256sum
```

Prema uputama za SIS-API-LAB očekuje se adresa u rasponu 192.168.56.101–192.168.56.254, bez zadane IPv4 ili IPv6 rute prema internetu. Za upit o ruti do 1.1.1.1 očekuje se poruka o nedostupnoj mreži. Ako izolacija nije potvrđena, prije pokretanja servisa provjeriti postavke s nastavnikom. Oznaka `??` uz skripte prenesene ZIP-om znači da ih lokalni Git na VM-u još ne prati.

## Preporuke za otvorene provjere

Sljedeći kriteriji služe kao prijedlog za buduću provjeru. Projektni tim treba ih usuglasiti prije ocjenjivanja. Iz postojećih mjerenja ne može se odrediti primjerena brojčana granica za svaku kontrolu.

| Provjera | Preporuka | Dokaz potreban za zaključak |
| --- | --- | --- |
| API8-05 | Prema [OWASP smjernicama za upravljanje tajnama](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) ograničiti pristup ključu i odrediti tko ga mijenja i kada. | Evidencija izvora konfiguracije servisa, prava pristupa i postupka zamjene ključa, bez njegove vrijednosti. |
| API2-08 | Utvrditi koji sloj ograničava učestalost prijava i definirati kada prestaje privremeno ograničenje. Vidjeti [OWASP API2](https://api-security.owasp.org/editions/2023/en/0xa2-broken-authentication/). | Pravilo postavljeno u aplikaciji ili vanjskoj komponenti i izolirani test tog pravila s kontroliranim vremenom. |
| API2-09 | Definirati trenutak prestanka valjanosti sesije. Ako odjava mora odmah prekinuti pristup, predvidjeti poslužiteljski opoziv prema [OWASP smjernicama za REST](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html). | Dokumentirano očekivanje nakon odjave i rezultat provjere životnog ciklusa testne sesije na poslužitelju. |
| API4-05 | Odvojeno definirati kvotu po vlasniku i najveću veličinu stranice popisa prema [OWASP API4](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/). | Rezultati provjere granice kvote i straničenja u privremenoj bazi, uključujući očuvanost podataka ostalih korisnika. |
| API6-02 | Procijeniti posljedice uzastopnih administratorskih brisanja. Ako su neprihvatljive, definirati kada je potrebno dodatno odobrenje prema [OWASP API6](https://api-security.owasp.org/editions/2023/en/0xa6-unrestricted-access-to-sensitive-business-flows/). | Obrazložena odluka o primjenjivosti i, ako se kontrola zahtijeva, provjera odluke o odobrenju na simuliranom stanju. |

## Zaključak

U provjerenim scenarijima sve tri uloge poštovale su granice vlasništva nad bilješkama, a korisnici bez administratorske uloge nisu mogli upravljati računima. Jedino ponovljeno odstupanje od zadanog kriterija bilo je **API4-03**. U oba je okruženja iznad propisane granice zabilježen HTTP 201 i jedan novi zapis u privremenoj bazi. Stoga je prvi prioritet provjeriti provedbu ograničenja veličine zahtjeva.

Ručno su naknadno potvrđene dvije od sedam prvotno neizvedenih provjera. Preostalih pet zadržava status **NOT TESTED**. Njihovo zatvaranje zahtijeva dodatne podatke o postavkama servisa ili odluke o očekivanom ponašanju aplikacije. Izvorni izvještaji, aplikacija i regresijski testovi ostali su neizmijenjeni.
