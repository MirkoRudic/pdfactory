# ATTEMPTS — šta je probano (R21)

Pre svakog predloga rešenja pročitaj ovo. Ono što je palo ne predlaže se ponovo bez novog razloga.
Format: datum / verzija — šta je probano → **radi / ne radi / delimično** — zašto.

## Ažuriranje instalirane kopije
- 25.11 / 0.4.7 — Setup pokrenut odmah iz app → **ne radi**: app (pythonw) još radi, Restart Manager ne može da je ugasi, Inno sa `/SUPPRESSMSGBOXES` bira Abort.
- 25.11 / 0.4.8 — skriven PowerShell čeka PID app pa pokreće Setup → **ne radi**: na računaru u radionici installer se nikad nije pokrenuo (nema setup.log).
- 26.11 / 0.4.10 — Setup dobija `/WAITPID=<pid>` i sam čeka u `InitializeSetup` → **radi**: računar u radionici (Windows 10) se sam ažurirao na 0.5.0, 0.5.2 i 0.5.4 u pozadini (setup.log: „waiting for pid“, „Installation process succeeded“, 27. i 30.11).
- 0.3.6 — Update ugasio app, verzija ostala ista → uzrok nije utvrđen; od 0.3.8 postoji `data\updates\setup.log`.

## Podrazumevani PDF program
- 0.4.7 — `.pdf` + OAIF 0x23 → **ne radi** na Windows 10 (samo poruka „go to Settings“).
- 0.4.9 — „Open with“ nad malim PDF-om (OAIF 0x05) → **radi** na Windows 10 (27.11: posle izbora `PDF default is 'PDFactory.PDF'`). `faulthandler` pri tom upiše „Windows fatal exception 0x80010108“ u crash.log, ali app radi dalje (izuzetak koji Windows sam obradi).
- Čitanje izbora iz registra (`UserChoice`) → **ne radi** na novom Windows 11 (`UserChoiceLatest`); `AssocQueryString` → radi, uz rezervu iz registra posle promene ProgID-a.
- Installer otvara Windows podešavanja pre Finish → **loše** (bez objašnjenja); sada app pita u svom dijalogu.

## Veliki fajlovi i čuvanje
- 28.12 — PDF od 2,1 GB iz memorije → **ne radi** (access violation u PyMuPDF-u obara app). 29.12 / 0.6.34 — ista vrsta fajla od 2,5 GB sa putanje, iz kopije na disku → **radi** na Linux-u (Save 12 s) i na laptopu (Save 2 min), vrh memorije 2,8 GB.
- 29.12 / 0.6.34 — `garbage=2` umesto 3 preko 5.000 objekata → **radi**: 10.000 strana 1,8 s umesto 33 s; obrnut redosled 10.000 strana 9 s umesto 47 s (od toga app stoji 7 s).

## Izmene i OCR
- Isticanje kao highlight anotacija → **ne radi** na rotiranoj strani (izobličeno); providan pravougaonik radi.
- Ispravka teksta po spanu → **ne radi** (mrvice, jedna linija je deset spanova); po celoj liniji radi.
- OCR na sivom pixmap-u → **ne radi** (prazan tekst); RGB radi.
- `.page { overflow: hidden }` → **ne radi** (fokus skroluje stranu bočno); `clip` radi.
- 27.11 QA — OCR samo za strane sa < 20 znakova → **ne radi** (svako otvaranje + čuvanje dodaje sloj); „bez ikakvog teksta“ → **ne radi** (preskače skenove sa zaglavljem); sada: vidljivo < 20 i bez nevidljivog sloja.
- 27.11 QA — uspravna linija po obliku okvira (visina > 1,5 × širina) → **ne radi** (blokira „1.“, „a)“); po pravcu teksta (`dir`) radi.

## Prozor
- 0.5.3–0.5.4 — Edge `--app`: X zatvara odmah, pokretač prati prozor po naslovu i ponovo ga otvara da pita → **delimično** (prozor nestane pa se vrati).
- 30.11 / 0.6.0 — sopstveni prozor (pywebview 6.2.1 + WebView2, pythonnet 3.2.1) → **radi** na laptopu (Python 3.14): pitanje na X bez nestajanja, dvoklik na PDF u isti prozor, bez Edge menija.
- 8.12 — SHOpenWithDialog u niti app (CoInitialize, bez petlje poruka) → **ne radi**: Windows fatal exception 0x80010108 (RPC_E_DISCONNECTED) obori celu app (5× u crash.log u radionici). Sada u posebnom kratkom procesu (`_open_with_isolated`).
- 8.12 — atexit pythonnet.unload pozvan iz druge niti dok radi prozor (hardexit 1.0) → **ne radi**: access violation pri izlasku. hardexit 1.1 ga odjavljuje.
- 8.12 — win32print.DocumentProperties (DM_IN_PROMPT) iz niti servera → **ne radi**: drži GIL dok je prozor drajvera otvoren; ceo proces stane (/health, prozor app, i sam prozor drajvera ne reaguje — L18050 u radionici). Sada ctypes `DocumentPropertiesW` (pušta GIL), DEVMODE kao bajtovi, štampa sa njima kroz `CreateDCW`.
- 9.12 — hardexit 1.1 (odjavljen samo pythonnet.unload) → **nije dovoljno**: clr_loader.netfx registruje svoj `_release` (pyclr_finalize) i isti access violation (laptop). 1.2 odjavljuje i njega.
- 16.12 — OCR u niti servera (Tesseract kroz PyMuPDF) → **ne radi** za veće skenove: drži GIL, strane i sličice prazne dok traje (101 s za 15 strana). Sada poseban proces `ocrworker`.
