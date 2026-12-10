# STANJE — PDFactory (27.11.2026)

## Gde smo
- 0.6.28 (10.12.): dugme štampača i „Printer settings“ imaju razmak od ivice (UI15; `.row button` padding 0 od 0.1.13); ui_menus meri `cramped()` u Print.
- 0.6.27 (10.12.): Settings bez dugmeta Close, X gore desno (kao Košnica); About: radionica „Ožiljak“, adresa izvornog koda (AGPL), pythonnet i WebView2 u licencama.
- 0.6.26 (10.12.): Save levo do Open; pretraga u gornjoj traci desno, traka za pretragu ispod kartica uklonjena (strana počinje odmah ispod kartica).
- 0.6.25 (10.12.): opisi na svim dugmićima sa ikonicom (tooltip.js 1.0, UI31); zum: Actual size (100%) i Fit page.
- 0.6.24 (9.12.): linkovi u PDF-u rade (veb/mejl uz potvrdu sa adresom, unutrašnji odmah).
- 0.6.23 (9.12.): test u radionici na 0.6.21 prošao (Ctrl+Shift+P, Printer settings L18050 bez zamrzavanja, Open with bez pada). Zamrzavanje + restart Windows-a se sada prijavljuje (crashreport 1.5).
- 0.6.22 (9.12.): pad pri izlasku na laptopu (access violation, clr_loader _release iz hardexit dok radi prozor) — hardexit 1.2; crashreport 1.4.
- 0.6.21 (8.12.): Printer settings više ne zamrzava app (pywin32 DocumentProperties držao GIL → server, prozor i prozor drajvera stali; sada ctypes); „Update now“ ne pokreće installer dvaput; crashreport 1.3 (state.json nije izveštaj).
- 0.6.19 (8.12.): izveštaj o padu u formatu L9 (crashreport 1.2): uzrok u jednom redu, detalji na klik, isti pad = ista poruka ×N.
- 0.6.18 (8.12.): prvi build sa ciljem izveštaja (tajne CRASH_TG_TOKEN/CRASH_TG_CHAT, grupa AppReports, bot VAJB reports).
- 0.6.17 (8.12.): izveštaji o padu bez podešavanja kod korisnika: cilj ugrađuje build iz GitHub tajni, u Log samo prekidač (podrazumevano uključen); bez imena fajlova, foldera i imena računara (crashreport 1.1). Čeka tajne CRASH_TG_TOKEN i CRASH_TG_CHAT.
- 0.6.15 (8.12.): Settings po UI12 (dve kolone, settingsnav.js 1.1): General, Log (na vrhu Crash reports) (lista odmah u oblasti, period, pretraga, Open folder), Version, About (bez „More“), Uninstall.
- 0.6.14 (8.12.): uzrok padova u radionici (crash.log): Windows prozor „Open with“ (izbor podrazumevanog) u niti app → 0x80010108, sada u posebnom procesu; pad pri izlasku u pythonnet unload (hardexit 1.1); crash.log dobija liniju sa vremenom pri svakom startu.
- 0.6.13 (8.12.): izveštaj o padu u Telegram grupu (Settings → Crash reports, modul crashreport 1.0); povod: pad na Ctrl+Shift+P u radionici 8.12, uzrok nepoznat (dnevnik je samo na tom računaru).
- 0.6.12 (4.12.): zum dole desno, tanji klizač; broj strane dole levo.
- 0.6.11 (4.12.): komande za zum dole levo (Fit page, procenat sa listom, -, klizač, +); broj strane dole desno.
- 0.6.10 (4.12.): kartica sa imenom fajla se vidi i kad je otvoren samo jedan fajl.
- 0.6.9 (4.12.): dvoklik na PDF dovodi prozor napred i maksimizuje ga (otvarao se iza drugih prozora); appwindow 1.4.
- 0.6.8 (3.12.): restart posle ažuriranja čeka slobodan port, ne samo da stari server prestane da odgovara (laptop: WinError 10048, nova verzija se nije podigla — dnevnik 23:10 i 23:43); dugme Verzija ima ikonicu i natpis i dok traje provera.
- 0.6.7 (3.12.): restart posle ažuriranja ugasi stari proces i kad visi pri zatvaranju (laptop 3.12: 0.6.5 → 0.6.6 app se ugasila i nije upalila; verovatno appwindow 1.0 destroy, nije potvrđeno iz dnevnika).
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
- Nije potvrđeno na pravom Windows-u: štampa, Windows prozori za otvaranje/čuvanje, installer i deinstalacija, tiho ažuriranje, gašenje Edge „Help me write“.
- 0.3.6 na drugom računaru: „Update“ ugasio app, verzija ostala ista — uzrok nije utvrđen (od 0.3.8 postoji `setup.log`).
- Kod za staro ime (pre 0.4.0) može da se obriše kad sve kopije pređu 0.4.0.
- Iz QA: potpisivanje ažuriranja i ručno odobrenje objave (Mirko: kasnije); fiksne verzije akcija u workflow-u.

## Odluke
- UI i brojevi na engleskom (Mirko, 23.11.). Licenca AGPL 3.0 zbog PyMuPDF.
- OCR bez dugmeta: strane bez teksta se prepoznaju u pozadini.
