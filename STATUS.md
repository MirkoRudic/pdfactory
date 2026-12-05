# STANJE — PDFactory (05.12.2026)

## Gde smo
- 0.6.15 (5.12.): QA 05.12 (krug 3) — Pages: traka prati visinu sadržaja, Delete / Split / Extract se mogu kliknuti na uskom prozoru (S2, bio je mrtav klik ispod ~740 px); dugačko ime u nedavnim se prelama, bez bočnog skrola na početnom ekranu.
- 0.6.14 (5.12.): QA 05.12 (krug 2) — uzak prozor (640–900 px, pola ekrana): dugmad zaglavlja se ne preklapaju (klik na Pages je čuvao fajl); ispod 600 px zaglavlje u dva reda; Save pod „jedan dijalog“ (dvoklik = jedan upis).
- 0.6.13 (5.12.): QA 05.12 — skok na stranu (Home/End, pretraga) pokazuje vrh strane; Quit pita i bez izmena; dvoklik/prečica ne otvara drugi Print/Settings (dve štampe); oštećen PDF iz dvoklika javlja „damaged file“, ostali se otvore; Settings → Uninstall i gašenje iz ikonice rade (bile 500); localguard 1.1 (tuđa stranica odbijena i za GET); ATTEMPTS dopunjen od 30.11.
- 0.6.12 (4.12.): zum dole desno, tanji klizač; broj strane dole levo.
- 0.6.11 (4.12.): komande za zum dole levo (Fit page, procenat sa listom, -, klizač, +); broj strane dole desno.
- 0.6.10 (4.12.): kartica sa imenom fajla se vidi i kad je otvoren samo jedan fajl.
- 0.6.9 (4.12.): dvoklik na PDF dovodi prozor napred i maksimizuje ga (otvarao se iza drugih prozora); appwindow 1.4.
- 0.6.8 (3.12.): restart posle ažuriranja čeka slobodan port, ne samo da stari server prestane da odgovara (laptop: WinError 10048, nova verzija se nije podigla — dnevnik 23:10 i 23:43); dugme Verzija ima ikonicu i natpis i dok traje provera.
- 0.6.7 (3.12.): restart posle ažuriranja čeka da /health ćuti, pa gasi stari proces — nije radilo (WinError 10048, port), vidi 0.6.8 i ATTEMPTS.
- 0.6.6 (3.12.): ikonica na traci je PDFactory, ne Python (appwindow 1.3: svoj AppUserModelID + WM_SETICON; razvojna kopija radi kroz pythonw osnovnog Python-a); dugačko ime štampača se prelama, ne skraćuje sa „…“ (UI1).
- 0.6.5 (3.12.): Print → „Printer settings“ otvara podešavanja drajvera (preseti za sublimaciju); nije provereno na Windows-u.
- 0.6.4 (3.12.): obaveštenje imenuje i Chrome; test `tests/ui_menus.py` (meni vidljiv i iz dijaloga).
- 0.6.3 (3.12.): izbor štampača u Print se otvara (meni je bio iza dijaloga).
- 0.6.2 (3.12.): app na 3 min proverava da li je podrazumevani; kad Adobe uzme .pdf, traka ili Windows obaveštenje sa izborom jednim klikom.
- 0.6.1 (3.12.): traka „no longer the default“ nestaje posle Restore; Adobe ne uzima .pdf pri pokretanju (Adobe-ov ključ).
- 0.6.0 (30.11.): sopstveni prozor (WebView2); proveren na laptopu, računar u radionici čeka tiho ažuriranje.
- 0.5.6 (30.11.): Save aktivno samo sa izmenama; Edit otvara Edit text; izabrana pa nepromenjena linija ne menja dokument.
- 0.5.5 (30.11.): kopiranje teksta kao u fajlu (dupli klik bira celu reč sa crticama, novi redovi, bez viška razmaka).
- 0.5.4 (30.11.): gašenje pita Save / Don't save / Cancel (i na X: prozor se ponovo otvori i pita); posle gašenja fajlovi se ne vraćaju.
- 0.5.3 (30.11.): X na prozoru gasi app; „Keep in tray when closed“ u Settings → Windows.
- 0.5.2 (27.11.): izlaz kroz modul `hardexit` (P11).
- 0.5.1 (27.11.): ostaci QA — izmene ostaju posle restarta servera (`data/session`), slika na svim stranama, PowerShell navodnici, moduli, `hard_exit`, `--instaliraj` pita u app.
- 0.5.0 (27.11.): prvi pun QA — 14 popravki (vidi QUALITY_REPORT.md), spojeno u main uz 0.4.10 (Setup sam čeka da se app ugasi, /WAITPID).
- Verzija 0.4.9 (26.11.): izbor podrazumevanog PDF programa kroz Windows „Open with“ nad malim PDF-om (Windows 10).
- 0.4.8: installer čeka da se app ugasi (Restart Manager na Windows 10 nije mogao da je zatvori).
- 0.4.0–0.4.6 (24.11.): sva imena PDFactory, F9, bez Edge mini menija, pretraga centrira pogodak.
- Installer `PDFactory-Setup.exe` pravi GitHub Actions na svaki push; gotov fajl na grani `dist`. Deli se drugarima.

## Otvoreno
- QA 05.12 svez-2, ostali P2: ime dugmeta na prelaz mišem ispod 780/900 px (SPEC obećava, nema ga); 390 px Settings/Edit/Pages zum odsečeni (ispod min. prozora); dvoklik na Quit zatvara dijalog; test da je link sa tuđe stranice na `/` odbijen; API 500 umesto 400 (page van opsega, show-in-folder bez path).
- QA 05.12, ostalo (P2): Settings nije u dve kolone (UI12, settingsnav); prazni except u app/winsetup.py, PDFactory.pyw, install.pyw (F10); `/api/open` sa više fajlova gubi dobre kad je jedan oštećen (isti obrazac kao L1, predlog); vidi QUALITY_REPORT.md.
- Nije potvrđeno na pravom Windows-u: štampa, Windows prozori za otvaranje/čuvanje, installer i deinstalacija, tiho ažuriranje, gašenje Edge „Help me write“.
- 0.3.6 na drugom računaru: „Update“ ugasio app, verzija ostala ista — uzrok nije utvrđen (od 0.3.8 postoji `setup.log`).
- Kod za staro ime (pre 0.4.0) može da se obriše kad sve kopije pređu 0.4.0.
- Iz QA: potpisivanje ažuriranja i ručno odobrenje objave (Mirko: kasnije); fiksne verzije akcija u workflow-u.

## Odluke
- UI i brojevi na engleskom (Mirko, 23.11.). Licenca AGPL 3.0 zbog PyMuPDF.
- OCR bez dugmeta: strane bez teksta se prepoznaju u pozadini.
