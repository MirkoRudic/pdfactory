# STANJE — PDFactory (30.12.2026)

## Gde smo
- 0.6.37 (30.12.): UI1 — dugo ime ne izlazi iz okvira dugmeta ni menija (pravilo iz base.css 1.12, stavke desnog klika se prelamaju). Proba u pregledaču; na Windows-u nije ručno provereno.
- 0.6.36 (30.12., PR): Save posle preimenovanja ili premeštanja otvorenog fajla pita gde da sačuva, ne pravi nov fajl pod starim imenom. Fajl se ne zaključava. Na pravom Windows-u nije ručno provereno.
- 0.6.35 (30.12.): popravke iz QA 05.12. koje su još važile — Uninstall gasi app, dvoklik na Print/Save/Settings otvara jedan dijalog, Quit pita, skok na stranu pokazuje njen vrh, uzak prozor (zaglavlje i traka Pages), dugačko ime u nedavnim, localguard 1.2. Grana `qa-2026-12-05` je zastarela, ne spajati je.
- 0.6.34 (29.12., PR): popravke posle testa izdržljivosti — fajl preko 2 GB, brzo čuvanje dugih dokumenata, memorija prozora i ubačenih slika, upozorenje za potpisan PDF, rezerva po dokumentu, pun disk, `.pfsave` ostaci, oštećeni PDF. Fajl od 2,5 GB proban na Linux-u i na laptopu (Windows 11): Save 2 min, od toga app do 25 s ne odgovara.
- 0.6.33 (28.12., PR): zaključane biblioteke i alati, naša kopija, objava kao nacrt koji Mirko odobrava, povratak na prethodnu verziju, nedeljni test na Windows-u. Povratak je proveren na lažnim podacima, na pravoj instaliranoj kopiji nije.
- 0.6.32 (17.12., grana `ui33-37`): RULES_UI UI33–UI37 — base.css 1.10, tooltip.js 1.1, novi moduli pill.js (pilula klizi između Read/Edit/Pages) i hold.js (dnevnik se briše držanjem); poruke u uglu u gomili sa kvačicom, posle brisanja strana „Undo“ u poruci; prekidač se izduži pa sleti; traka napretka preko `transform`. Proba u Chrome-u (Linux); na Windows-u nije provereno.
- 0.6.31 (16.12.): Split (i svaki izbor foldera) je padao: TypeError u `ask_folder` (BROWSEINFOW) — ispravljeno, test na Windows-u pravi strukturu bez prozora.
- 0.6.30 (16.12.): OCR u posebnom procesu — strane i sličice se iscrtavaju odmah i dok traje prepoznavanje; crteži i fotografije ne dobijaju lažni tekst.
- 0.6.29 (10.12.): testovi na Windows-u (GitHub Actions, `tests/run_windows.sh`); nađeno i ispravljeno: dodat tekst se na Windows-u kopirao sa NBSP umesto razmaka.
- 0.6.13–0.6.28 (8–10.12.): izveštaji o padu u Telegram grupu AppReports (L9, crashreport 1.5: cilj iz GitHub tajni, bez ličnih podataka, ×N, zamrzavanje); padovi iz radionice ispravljeni (Open with u posebnom procesu — winsetup 1.5; Printer settings bez GIL-a — ctypes; izlaz bez .NET pada — hardexit 1.2), test u radionici na 0.6.21 prošao; Settings po UI12 (X gore desno, Crash reports na vrhu Log); linkovi u PDF-u (potvrda adrese); zum Actual size / Fit page dole desno; opisi na dugmićima (UI31); Save levo, pretraga u gornjoj traci; About: radionica „Ožiljak“, izvorni kod; dugme štampača sa razmakom (UI15).
- 0.6.9–0.6.12 (4.12.): dvoklik na PDF → prozor napred i maksimizovan (appwindow 1.4); kartica fajla i za jedan dokument.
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
- Installer `PDFactory-Setup.exe` pravi GitHub Actions; posle objave je i na grani `dist`. Deli se drugarima.

## Otvoreno
- Nije potvrđeno na pravom Windows-u: štampa, Windows prozori za otvaranje/čuvanje, installer i deinstalacija, tiho ažuriranje, gašenje Edge „Help me write“.
- 0.3.6 na drugom računaru: „Update“ ugasio app, verzija ostala ista — uzrok nije utvrđen (od 0.3.8 postoji `setup.log`).
- Kod za staro ime (pre 0.4.0) može da se obriše kad sve kopije pređu 0.4.0.
- Iz QA: potpisivanje ažuriranja (Mirko: kasnije).

## Odluke
- UI i brojevi na engleskom (Mirko, 23.11.). Licenca AGPL 3.0 zbog PyMuPDF.
- OCR bez dugmeta: strane bez teksta se prepoznaju u pozadini.
