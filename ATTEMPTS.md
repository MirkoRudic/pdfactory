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
- 3.12 / 0.6.1 — Adobe-ov ključ `iAppDoNotTakePDFOwnershipAtLaunch(Win10)=1` (`keep_adobe_off`) da Acrobat ne uzme .pdf pri pokretanju → **nije potvrđeno**; da li sprečava i Adobe ažuriranje da vrati .pdf, nije provereno.
- 3.12 / 0.6.2 — `_watch_default` na 3 min: traka u prozoru ili balon iz ikonice kad drugi program uzme .pdf → **nije potvrđeno** na Windows-u.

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
- 30.11 / 0.6.0 — appwindow 1.0 bez AppUserModelID → **ne radi**: ikonica na traci je Python (venv `PDFactory.exe` pokreće pythonw osnovnog Python-a). 3.12 / 0.6.6 appwindow 1.3 (svoj AppUserModelID + WM_SETICON) → nije zapisano da je potvrđeno.
- 4.12 / 0.6.9 — dvoklik na PDF dok app radi: `appwindow.allow_foreground(pid)` pre `/api/show` i `show(maximize=True)` (SW_MAXIMIZE + SetForegroundWindow uz AttachThreadInput, appwindow 1.4) → **nije potvrđeno** na Windows-u.
- 5.12 / 0.6.14 — zaglavlje na uskom prozoru: grid `minmax(0,1fr) auto minmax(0,1fr)` bez `@media` → **ne radi** ispod ~850 px (Save preko „Pages“, klik čuvao fajl); natpisi skriveni po širini (900 / 780 px) + dva reda ispod 600 px → **radi** u Chromium-u na 390–1366 px (`tests/ui_header_widths.py`); WebView2 nije proveren.

- 5.12 / 0.6.14 — traka Pages `.obar` fiksne visine 56 px sa `flex-wrap` → **ne radi** ispod ~740 px (drugi red ispod trake, `#ogrid` preko Delete). 0.6.15: `min-height` 56 px + padding 10 px → **radi** u Chromium-u 390–1366 px (`tests/ui_pages_bar.py`).
- 5.12 / 0.6.14 — nedavni fajlovi `nowrap` u `.start` gridu → bočni skrol na svim širinama (scrollWidth do 2018). 0.6.15: prelom + `minmax(0,1fr)` kolona → **radi**.

## Restart posle ažuriranja
- 3.12 / 0.6.6 — laptop, 0.6.5 → 0.6.6: app se ugasila i nova se nije pokrenula. Prva pretpostavka (stari `appwindow.destroy()` 1.0 visi) nije dokazana; u 0.6.8 je iz dnevnika upisan uzrok WinError 10048 (port), isti kao u 0.6.7.
- 3.12 / 0.6.7 — `stop_old()` čeka da `/health` ćuti do 15 s, pa `taskkill /F /PID` → **ne radi**: 0.6.6 → 0.6.7 ponovo palo; stari server prestane da odgovara na `/health` pre nego što pusti port, novi server pada na WinError 10048 (dnevnik 3.12, 23:10 i 23:43; AGENTS i STATUS 0.6.8).
- 3.12 / 0.6.8 — `stop_old()` čeka slobodan port (`port_free`, bind sa SO_EXCLUSIVEADDRUSE) do 15 s, pa gasi stari pid → **nije potvrđeno** na laptopu.
