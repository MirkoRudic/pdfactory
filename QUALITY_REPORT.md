# PDFactory — pun QA (R20), 05.12.2026

**Pokrivenost 225/225 (OK 140, NALAZ 46, NE MOŽE 39); sveži prolaz: NIJE čist — drugi sveži prolaz našao S2 (stariji bag, nije od popravki). Po R20 QA ovde staje i čeka Mirka.**

Polazna verzija 0.6.12 (`main`, ce87b35), popravke na grani `qa-2026-12-05` → **0.6.14**. Na `main` ništa nije išlo — tiho ažuriranje kod tebe i drugara ne vuče ove popravke dok se grana ne spoji.

## Ukratko
| Nađeno | Potvrđeno (P0/P1 ≥ 80) | Popravljeno | Ostalo | Krugova |
|---|---|---|---|---|
| 46 nalaza od 5 pregledača + S1, S2 i 19 P2 iz dva sveža prolaza | 12 od 12 (+ S1) | 11 + modul localguard 1.2 i winsetup 1.5 | S2 (P1) + P2 spisak | 2 |

## Popravljeno (svaka sa testom koji pada bez nje: `tests/test_qa_1205.py`, `tests/ui_qa_1205.py`, `tests/ui_header_widths.py`)
- **S1 (P1)** uzak prozor 640–900 px (pola ekrana): Save je ležao preko „Pages“ — klik na Pages je **prepisivao original**. Zaglavlje se sada na svakoj širini 380–1400 px ne preklapa.
- **K2 (P1)** dugme Quit gasilo app bez pitanja.
- **K3 (P1)** dvoklik / Ctrl+P dok je dijalog otvoren → dva dijaloga i **dve štampe**; isto za Save, Save as, Settings, Open.
- **K1 (P1)** posle klika na sličicu, PageUp/Down, Home/End vrh strane (128 px) bio sakriven; u Edit se prvi red nije mogao kliknuti.
- **L1 (P1)** oštećen PDF iz dvoklika: ništa se nije otvaralo, ni dobri fajlovi iz iste ture, bez poruke. Sada poruka „damaged“, dobri se otvore.
- **L2 (P1)** Settings → Uninstall i `/api/ugasi` vraćali 500 (od 26.11): app je ostajala upaljena dok deinstaler radi.
- **B1 (P1)** tuđa stranica je mogla GET-om da pokupi PDF iz dvoklika i da isključi pitanje Save/Don't save pri X → localguard 1.2 odbija i GET.
- **PR2 (P1)** modul `winsetup.py` 1.5 dobio popravku navodnika ’ iz PDFactory 0.5.1 (za sledeće app).
- **PR3/D2** ATTEMPTS.md dopunjen (0.6.1–0.6.9, restart posle ažuriranja); **D1/K10** SPEC 100%; Save pod `oneDialog`; `title` → `aria-label` (UI4).

## Ostalo
- **S2 (P1, nije popravljeno — R20 staje posle drugog svežeg prolaza):** u Pages dugme **Delete** ne može da se klikne do ~740 px (uključuje 640 i 683). `.obar` (`app/static/app.css:173`) ima fiksnu visinu 56 px i prelama red, pa mreža strana leži preko drugog reda. Taster Delete i desni klik rade. Popravka je mala (visina `auto`), čeka tvoje „da“.
- **L3 (P1, 70)** nema zaštite od dva pokretanja: više PDF-ova odjednom dok app ne radi → tri prozora (Linux). Dnevnik laptopa 30.11–03.12 ima 10× WinError 10048 (port zauzet) — popravljeno u 0.6.8, od 04.12 nijedan; da li je L3 isti uzrok, nije dokazano.
- **PR4 (P2)** Podešavanja još u jednoj koloni (UI12).
- P2: K4 Esc zatvara i Settings; K5 Ctrl+S bez izmena upisuje; K6/K7/K9/K11 (390 px, lista fontova, dugo ime u nedavnim, kartica van vidljivog); K8 margina dugmeta štampača; L4 `.pfsave` ostaje pri neuspelom čuvanju; L5 istovremene izmene podešavanja; L6 neočekivan GitHub odgovor → 500; L7 neuspeo pip pri git ažuriranju (modul update 1.5 na grani vajb-osnova — kopirati); L8 pokvaren settings.json obara rute; L9 500 umesto poruke; PR1 15 praznih `except`; PR5 F5; PR6 OCR prioritet; B2 tvoj mejl u git istoriji javnog repoa (commit 549ce76); D3–D10 dokumentacija; svez: „Fit page“ = Auto, X u 1,2 s posle izmene gasi bez pitanja, `/api/open` sa više fajlova gubi dobre kad je jedan oštećen, Settings 390 px bočni skrol, rute strana van opsega → 500.

## Proveri ti (QA ovo ne može)

1. **1. Instalacija i Windows: Opcija „Make PDFactory the default“ u čarobnjaku → instalacija n** (installer (Windows))  
   na drugom računaru pokreni PDFactory-Setup.exe, štikliraj „Make PDFactory the default“ → instalacija ne otvara Windows podešavanja; pri prvom startu dijalog „Windows asks you to confirm…“ i na Choose Windows prozor sa PDFactory u listi → ako ne, pošalji snimak i data\updates\setup.log. (Dijalog u app proveren lažnim `ask:true`: tekst + Choose zove `/api/default-app`.) [korisnik-status]
2. **1. Instalacija i Windows: Dvoklik na `PDFactory-Setup.exe` → pravi čarobnjak sa ikonicom:** (installer (Windows))  
   dvoklik na PDFactory-Setup.exe → čarobnjak sa ikonicom, bez cmd prozora i bez administratora → ako ne, snimak ekrana. [korisnik-status]
3. **1. Instalacija i Windows: Windows pri prvom dvokliku jednom pita „Open“ (nepotpisan fajl)** (Windows SmartScreen)  
   prvi dvoklik na skinut Setup → samo jedno pitanje „Open“ → ako ima još pitanja, snimak. [korisnik-status]
4. **1. Instalacija i Windows: Deinstalacija (Windows → Aplikacije) → briše program, prečice, r** (deinstalacija (Windows))  
   Windows → Aplikacije → PDFactory → Uninstall → nema programa, prečica, PDF povezivanja ni foldera data → ako nešto ostane, pošalji šta. [korisnik-status]
5. **1. Instalacija i Windows: Start sa Windows-om uključen → app se pokrene bez prozora, samo** (start sa Windows-om)  
   uključi Start with Windows, restartuj računar → samo ikonica pored sata, bez prozora → ako se otvori prozor ili nema ikonice, javi. [korisnik-status]
6. **1. Instalacija i Windows: Prozor je sopstveni prozor app (WebView2), bez menija pregledača** (WebView2 prozor)  
   pokreni PDFactory → prozor bez menija pregledača; na računaru bez WebView2 otvara se Edge prozor → ako ne, snimak. [korisnik-status]
7. **1. Instalacija i Windows: X na prozoru → PDFactory se ugasi; sledeći start nema ranije otv** (X na prozoru (pywebview))  
   izmeni stranu, X → „Save changes to …?“; Cancel ostavlja app, Don't save gasi; ponovni start bez fajlova; uz „Keep in tray“ X samo sakrije → ako drugačije, javi koji korak. (Dijalog u prozoru proveren: Cancel/Don't save/Save, s10b.) [korisnik-status]
8. **1. Instalacija i Windows: Dvoklik na PDF (kad je podrazumevani) → fajl se otvori u PDFacto** (dvoklik na PDF u Explorer-u)  
   dok app radi i prozor je iza drugih, dvoklik na PDF → otvori se u istom prozoru, napred i maksimizovan → ako ne, javi. (Otvaranje u istom prozoru kroz `/api/open-external` provereno: s7 `after open-external tabs: ['ugovor_rot.pdf','land.pdf']`, nepostojeći fajl daje poruku „nema.pdf: The file doesn't exist.“) [korisnik-status]
9. **1. Instalacija i Windows: Ime i ikonica u Windows-u su „PDFactory“ (nikad „Python“). PDF f** (ikonice u Windows-u)  
   traka zadataka i Alt+Tab pokazuju „PDFactory“ i njegovu ikonicu, PDF fajlovi belu stranu sa crvenom ivicom → ako piše Python, snimak. [korisnik-status]
10. **1. Instalacija i Windows: Settings → Windows → „Set as default“ → Windows prozor „How do y** (Windows „Open with“)  
   Settings → Windows → Set as default → Windows prozor ispred app, izaberi PDFactory + Always → Settings sam pokaže „Default app“ → ako ne, snimak. (Praćenje u app provereno lažnim odgovorom: s10 `settings after default: Default app`.) [korisnik-status]
11. **1. Instalacija i Windows: Dok je PDFactory podrazumevani, Adobe Acrobat / Reader dobija sv** (registar (Adobe ključ))  
   posle nekoliko dana sa Acrobat-om proveri da .pdf ostaje PDFactory → ako se vrati na Acrobat, javi datum i verziju Acrobat-a. [korisnik-status]
12. **1. Instalacija i Windows: Server se ne pokrene za 15 s → fajl se otvori u Edge-u, da koris** (pokretač (Windows))  
   nije za ručnu probu osim ako server ne krene — ako se ikad PDF otvori u Edge-u umesto u PDFactory, pošalji dnevnik tog dana. [korisnik-status]
13. **3. Izmene (Edit): Edge ne nudi „Help me write“ nad poljima i ne pokazuje svoj meni nad ozn** (samo Edge / WebView2)  
   u Edit klikni u tekst-okvir i označi tekst na strani → nema „Help me write“ ni Edge mini menija → ako se pojavi, snimak. [korisnik-status]
14. **6. Čuvanje i štampa: Štampa → „Printer settings“ → prozor drajvera štampača (preseti, papi** (prozor drajvera (Windows))  
   Print → Printer settings → prozor drajvera ispred PDFactory, OK → dugme „Printer settings (custom)“, boja/obostrano nestanu, štampa sa presetom → ako ne, snimak. (Deo u app proveren: s6 `driver btn: Printer settings (custom)`, boja i obostrano sakriveni.) [korisnik-status]
15. **8. Ažuriranje (bez klikanja): Nova verzija se sama pronađe (na startu i svakog sata) i tih** (GitHub Releases + Windows)  
   posle sledeće objave ostavi app otvorenu sat vremena → Settings → Version pokaže „New version X“ bez trake → ako ne, pošalji dnevnik. [korisnik-status]
16. **8. Ažuriranje (bez klikanja): Instalira se sama kad nijedan prozor app nije otvoren (npr.** (tiho ažuriranje (Windows))  
   app samo pored sata (bez prozora) kad izađe nova verzija → posle ~1 h Settings pokazuje novu verziju, a ugašen prozor nije zatvaran → ako ne, pošalji data\updates\setup.log. [korisnik-status]
17. **POST /api/show-in-folder** (Windows Explorer)  
   otvori PDF → meni pored imena fajla → „Show in folder“ → Explorer se otvori sa označenim fajlom → ako ne, pošalji snimak ekrana i data\logs\pdfactory_<datum>.log [logika-status]
18. **POST /api/print/properties** (prozor drajvera (Windows))  
   Ctrl+P → „Printer settings“ → otvori se prozor drajvera ispred PDFactory, posle OK piše „Printer settings (custom)“ → ako ne, pošalji snimak i dnevnik [logika-status]
19. **POST /api/default-app** (Windows „Open with“)  
   klik na traku „Make default“ → Windows prozor „How do you want to open…“ → izaberi PDFactory → traka nestane → ako ne, pošalji dnevnik [logika-status]
20. **app/winsetup.py:73 os.replace(dst, old) # a running .exe can't be overwritt** (Windows)  
   posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status]
21. **app/winsetup.py:74 os.replace(tmp, dst)** (Windows)  
   posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status] isto kao #150
22. **app/winsetup.py:79 ok_flag.write_text(stamp)** (Windows)  
   posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status] isto kao #150 (PDFactory.ok pored PDFactory.exe)
23. **app/winsetup.py:115 f.write_text(script, encoding="utf-8-sig")** (Windows PowerShell)  
   Settings → Windows → uključi pa isključi „Start with Windows“ → prečica se pojavi/nestane u shell:startup → ako ne, pošalji dnevnik (red „powershell“) [logika-status]
24. **app/winsetup.py:210 (APP_DIR / "data" / "ask_default").write_text("1", encoding=** (Windows registar)  
   samo ako je postojala kopija pre 0.4.0 — posle starta app jednom pita za podrazumevani program → ako ne, pošalji dnevnik [logika-status]
25. **app/winsetup.py:430 f.write_bytes(body if ext == ".pdf" else b"")** (Windows „Open with“)  
   traka „Make default“ → izaberi PDFactory → ne otvori se prazan PDF „choose-default“ (samo prozor napred) → ako se otvori, pošalji snimak [logika-status]
26. **install.pyw:32 with open(LOG, "a", encoding="utf-8") as f:** (install.pyw (Windows, tkinter))  
   zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status]
27. **install.pyw:66 with open(LOG, "a", encoding="utf-8") as f:** (install.pyw)  
   zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status] isto kao #156
28. **install.pyw:153 LOCK.write_text(str(os.getpid()))** (install.pyw)  
   dva brza dvoklika na „Install PDFactory.vbs“ → samo jedan prozor instalacije → ako dva, pošalji install.log (provera-pa-upis brave nije atomska, napomena) [logika-status]
29. **PDFactory.pyw:144 subprocess.Popen([exe, f"--app={URL}", f"--user-data-dir={DA** (Edge (Windows))  
   pokreni sa --edge → otvori se Edge prozor bez menija pregledača → ako ne, pošalji dnevnik [logika-status]
30. **PDFactory.pyw:226 subprocess.Popen([exe, path])** (Windows)  
   ugasi app, preimenuj privremeno app\main.py, dvoklik na PDF → PDF se otvori u Edge-u → vrati ime; ako ne, pošalji dnevnik (red „server did not start“) [logika-status]
31. **PDFactory.pyw:282 subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture** (Windows taskkill)  
   Settings → Version → Update na git kopiji → app se vrati za <20 s → ako ne, pošalji dnevnik (redovi „port … still taken“, „did not stop“) [logika-status]
32. **app/selfupdate.py:113 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags** (Windows Setup)  
   instalirana kopija → Update → app se sama vrati na novu verziju za ~1 min → ako ne, pošalji data\updates\setup.log [logika-status]
33. **app/selfupdate.py:115 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags** (Windows)  
   instalirana kopija → Update → app se sama vrati na novu verziju za ~1 min → ako ne, pošalji data\updates\setup.log [logika-status] isto kao #170
34. **app/winsetup.py:58 r = subprocess.run([str(tmp), "-c", "import sys,pymupdf;prin** (Windows)  
   posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status] isto kao #150
35. **app/winsetup.py:117 r = subprocess.run(["powershell", "-NoProfile", "-ExecutionP** (Windows PowerShell)  
   Settings → Windows → uključi pa isključi „Start with Windows“ → prečica se pojavi/nestane u shell:startup → ako ne, pošalji dnevnik (red „powershell“) [logika-status] isto kao #153
36. **app/winsetup.py:527 subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & "{exe[-** (Windows deinstaler)  
   instalirana kopija → Settings → Uninstall → PDFactory nestane iz Aplikacija i sa diska → ako ne, pošalji snimak (vezano za L2: app se pre toga ne gasi) [logika-status]
37. **app/winsetup.py:655 subprocess.Popen(["explorer", "/select,", str(Path(path))],** (Windows Explorer)  
   otvori PDF → meni pored imena fajla → „Show in folder“ → Explorer se otvori sa označenim fajlom → ako ne, pošalji snimak ekrana i data\logs\pdfactory_<datum>.log [logika-status] isto kao #95
38. **install.pyw:64 p = subprocess.Popen([str(c) for c in cmd], cwd=APP, stdout=** (install.pyw)  
   zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status] isto kao #156
39. **install.pyw:140 subprocess.Popen([str(PYW), str(APP / "PDFactory.pyw"), "--i** (install.pyw)  
   zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status] isto kao #156 (posle instalacije se otvori PDFactory)

---

# GOTOVO — PDFactory

## Pun QA, 27.11.2026 (grana `qa-2026-11-27`, verzija 0.5.0) — prvi prolaz po R20
5 pregledača (korisnik po SPEC-u u pregledaču, logika, pravila, bezbednost, dokumentacija) → 4 agenta za potvrdu → popravke → krug 2 (pregled popravki + bezbednost nad promenjenim fajlovima) → popravke kruga 2.

**Popravljeno (svaka sa testom koji pada bez popravke; `tests/test_qa.py`, `test_qa_api.py`, `test_qa_js.js`):**
- Čuvanje posle brisanja / redosleda / okretanja strana gubilo je sadržaj (bookmarks), metapodatke i unutrašnje linkove.
- Spojeni formulari sa istim imenom polja: vrednost drugog se gubila. Radio grupa: čuvale su se sve opcije kao izabrane.
- OCR: svako otvaranje + čuvanje dodavalo je još jedan nevidljiv sloj (dupli tekst u pretrazi); reči na okrenutom skenu imale su pogrešnu širinu.
- Okretanje strane spljoštavalo je ubačenu sliku.
- Podela je tiho prepisivala postojeći fajl istog imena (sada ide u `data/rezerva`).
- Podešavanje teme se upisivalo u stranicu bez provere (ubacivanje HTML-a).
- Pokretač je brisao korisnikov fajl `choose-default.pdf` bilo gde (sada samo marker u `data/tmp`).
- Ažuriranje git kopije zatvaralo je prozor i otvaralo nov (V2/V5); prozor se sad sam osveži i kad restart nije on tražio.
- Poslednja radnja se nije čuvala za slučajno zatvoren prozor; Undo posle vraćanja je brisao oznaku „nesačuvano“.
- Dugmad u dijalozima bila su na srpskom u engleskom UI (dialog.js 1.1).
- Edit text na uspravnoj liniji (bočni tekst, strana sa rotacijom) ostavljao je ostatke i pisao preko susednih linija — sada poruka.
- Dokumentacija: deljenje, Quit (P4), ažuriranje instalirane kopije, javni repo, testovi.

**Ostalo (nije popravljeno, odluka ili veći posao):**
- **Ažuriranje nije potpisano** (P0 rizik): app tiho instalira poslednji .exe sa GitHub-a uz proveru samo veličine; svaki push sa novom verzijom ide svima bez ljudske provere. Predlog: SHA256/potpis u release-u + ručno odobrenje objave. Isto za build: akcije i preuzimanja bez fiksnih verzija.
- Popravljeno u 0.5.1 (27.11): izmene posle restarta servera (kopije u `data/session`), slika „na svim stranama“ posle brisanja strane, PowerShell navodnici ’ ‘ (`winsetup._psq`), zastareli moduli (update 1.2, base.css 1.4, F10 komentari), prazni `except` sa komentarom, izlaz kroz `hard_exit` (čisti `data/tmp`, poslednji red dnevnika), `--instaliraj` pita u app umesto Windows prozora, `ui_flow.py` bez dugmeta „Recognize text“.
- Ostalo: sitne razlike SPEC/AGENTS (D5–D16).

**Nije provereno (Linux):** štampa, Windows dijalozi, installer i deinstalacija, ikonica pored sata, Edge meniji, tiho ažuriranje instalirane kopije, srpski OCR.

**Potrošnja:** 11 agenata (5 pregled, 4 potvrda, 1 potvrda UI, 1 krug 2), ~2,1 M tokena agenata; ~1 h 10 min.
