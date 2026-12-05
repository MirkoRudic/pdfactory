# QUALITY COVERAGE: pdfactory

Napravio `vajb-osnova/moduli/qa/popis.py`. Status: OK | NALAZ <id> | NE MOŽE <razlog>. Prazno = nije provereno.
QA nije gotov dok `popis.py <app> --provera` ne prođe. Redove koje skripta ne vidi agent dopiše pre provere.

## SPEC (63)

Za svaki red: radi kako piše, u svakoj varijanti koja se na to odnosi.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 1 | SPEC | 1. Instalacija i Windows: Opcija „Make PDFactory the default“ u čarobnjaku → instalacija n | SPECIFICATION.md:16 | NE MOŽE installer (Windows) | Mirko: na drugom računaru pokreni PDFactory-Setup.exe, štikliraj „Make PDFactory the default“ → instalacija ne otvara Windows podešavanja; pri prvom startu dijalog „Windows asks you to confirm…“ i na Choose Windows prozor sa PDFactory u listi → ako ne, pošalji snimak i data\updates\setup.log. (Dijalog u app proveren lažnim `ask:true`: tekst + Choose zove `/api/default-app`.) [korisnik-status] |
| 2 | SPEC | 1. Instalacija i Windows: Dvoklik na `PDFactory-Setup.exe` → pravi čarobnjak sa ikonicom: | SPECIFICATION.md:17 | NE MOŽE installer (Windows) | Mirko: dvoklik na PDFactory-Setup.exe → čarobnjak sa ikonicom, bez cmd prozora i bez administratora → ako ne, snimak ekrana. [korisnik-status] |
| 3 | SPEC | 1. Instalacija i Windows: Windows pri prvom dvokliku jednom pita „Open“ (nepotpisan fajl) | SPECIFICATION.md:18 | NE MOŽE Windows SmartScreen | Mirko: prvi dvoklik na skinut Setup → samo jedno pitanje „Open“ → ako ima još pitanja, snimak. [korisnik-status] |
| 4 | SPEC | 1. Instalacija i Windows: Deinstalacija (Windows → Aplikacije) → briše program, prečice, r | SPECIFICATION.md:19 | NE MOŽE deinstalacija (Windows) | Mirko: Windows → Aplikacije → PDFactory → Uninstall → nema programa, prečica, PDF povezivanja ni foldera data → ako nešto ostane, pošalji šta. [korisnik-status] |
| 5 | SPEC | 1. Instalacija i Windows: Start sa Windows-om uključen → app se pokrene bez prozora, samo | SPECIFICATION.md:20 | NE MOŽE start sa Windows-om | Mirko: uključi Start with Windows, restartuj računar → samo ikonica pored sata, bez prozora → ako se otvori prozor ili nema ikonice, javi. [korisnik-status] |
| 6 | SPEC | 1. Instalacija i Windows: Prozor je sopstveni prozor app (WebView2), bez menija pregledača | SPECIFICATION.md:21 | NE MOŽE WebView2 prozor | Mirko: pokreni PDFactory → prozor bez menija pregledača; na računaru bez WebView2 otvara se Edge prozor → ako ne, snimak. [korisnik-status] |
| 7 | SPEC | 1. Instalacija i Windows: X na prozoru → PDFactory se ugasi; sledeći start nema ranije otv | SPECIFICATION.md:22 | NE MOŽE X na prozoru (pywebview) | Mirko: izmeni stranu, X → „Save changes to …?“; Cancel ostavlja app, Don't save gasi; ponovni start bez fajlova; uz „Keep in tray“ X samo sakrije → ako drugačije, javi koji korak. (Dijalog u prozoru proveren: Cancel/Don't save/Save, s10b.) [korisnik-status] |
| 8 | SPEC | 1. Instalacija i Windows: Dvoklik na PDF (kad je podrazumevani) → fajl se otvori u PDFacto | SPECIFICATION.md:23 | NE MOŽE dvoklik na PDF u Explorer-u | Mirko: dok app radi i prozor je iza drugih, dvoklik na PDF → otvori se u istom prozoru, napred i maksimizovan → ako ne, javi. (Otvaranje u istom prozoru kroz `/api/open-external` provereno: s7 `after open-external tabs: ['ugovor_rot.pdf','land.pdf']`, nepostojeći fajl daje poruku „nema.pdf: The file doesn't exist.“) [korisnik-status] |
| 9 | SPEC | 1. Instalacija i Windows: Kartica sa imenom fajla se vidi uvek kad je otvoren bar jedan fa | SPECIFICATION.md:24 | OK | [dokumentacija-status] app.js:213 `tabs.hidden = !S.docs.length` |
| 10 | SPEC | 1. Instalacija i Windows: Zum je dole desno: Fit page, procenat sa listom (Auto, Fit width | SPECIFICATION.md:25 | NALAZ D1,D5 | [dokumentacija-status] index.html:150-155 redosled i klizač 25–400 % (app.js:1679-1685) odgovaraju; „Fit page“ = isto što i „Auto“ (D5) |
| 11 | SPEC | 1. Instalacija i Windows: Ime i ikonica u Windows-u su „PDFactory“ (nikad „Python“). PDF f | SPECIFICATION.md:26 | NE MOŽE ikonice u Windows-u | Mirko: traka zadataka i Alt+Tab pokazuju „PDFactory“ i njegovu ikonicu, PDF fajlovi belu stranu sa crvenom ivicom → ako piše Python, snimak. [korisnik-status] |
| 12 | SPEC | 1. Instalacija i Windows: Settings → Windows → „Set as default“ → Windows prozor „How do y | SPECIFICATION.md:27 | NE MOŽE Windows „Open with“ | Mirko: Settings → Windows → Set as default → Windows prozor ispred app, izaberi PDFactory + Always → Settings sam pokaže „Default app“ → ako ne, snimak. (Praćenje u app provereno lažnim odgovorom: s10 `settings after default: Default app`.) [korisnik-status] |
| 13 | SPEC | 1. Instalacija i Windows: Dok PDFactory radi (i pored sata), na ~3 minuta proverava da li | SPECIFICATION.md:28 | NALAZ D8 | [dokumentacija-status] main.py:636-660 (180 s, traka lostDefault, notify jednom po promeni); SPEC sam sebi protivreči (non-goal „Windows obaveštenja“) |
| 14 | SPEC | 1. Instalacija i Windows: Neki drugi program (npr. Adobe posle ažuriranja) uzme .pdf → pri | SPECIFICATION.md:29 | OK | [dokumentacija-status] app.js:1592-1604 traka + Restore, nestaje kad is_default; Settings app.js:1459 |
| 15 | SPEC | 1. Instalacija i Windows: Dok je PDFactory podrazumevani, Adobe Acrobat / Reader dobija sv | SPECIFICATION.md:30 | NE MOŽE registar (Adobe ključ) | Mirko: posle nekoliko dana sa Acrobat-om proveri da .pdf ostaje PDFactory → ako se vrati na Acrobat, javi datum i verziju Acrobat-a. [korisnik-status] |
| 16 | SPEC | 1. Instalacija i Windows: Server se ne pokrene za 15 s → fajl se otvori u Edge-u, da koris | SPECIFICATION.md:31 | NE MOŽE pokretač (Windows) | Mirko: nije za ručnu probu osim ako server ne krene — ako se ikad PDF otvori u Edge-u umesto u PDFactory, pošalji dnevnik tog dana. [korisnik-status] |
| 17 | SPEC | 2. Otvaranje i čitanje: Open (krajnje levo u zaglavlju), Ctrl+O, prevlačenje fajla, nedavn | SPECIFICATION.md:35 | OK | [dokumentacija-status] index.html:18 Open levo; app.js:1702 Ctrl+O; :1765-1774 drop; nedavni main.py:192-195 |
| 18 | SPEC | 2. Otvaranje i čitanje: Oštećen PDF (dvoklik, Open) → poruka „The PDF can't be opened (dam | SPECIFICATION.md:36 | OK | [svez-2] oštećen PDF dvoklikom i Open: poruka „damaged“, dobri fajlovi iz iste ture se otvore (tests/test_qa_1205.py L1) |
| 19 | SPEC | 2. Otvaranje i čitanje: Dvoklik na Open / Save / Print / Settings ili Ctrl+O / Ctrl+P / Ct | SPECIFICATION.md:37 | OK | [svez-2] dvoklik i Ctrl+O/P/S/Shift+S: jedan dijalog, jedan upis, jedna štampa (tests/ui_qa_1205.py 14/14) |
| 20 | SPEC | 2. Otvaranje i čitanje: Uzak prozor (od 640 px, npr. pola ekrana): dugmad zaglavlja se nik | SPECIFICATION.md:38 | OK | [svez-2] 380–1400 px na svakih 10 px: nijedno dugme zaglavlja pokriveno; Pages posle izmene ne čuva fajl (tests/ui_header_widths.py 40/40). Pages „Delete“ do ~740 px — NALAZ S2 u drugom redu |
| 21 | SPEC | 2. Otvaranje i čitanje: Pri otvaranju zum je „Automatski“: prva strana stane po širini, na | SPECIFICATION.md:39 | OK | [dokumentacija-status] app.js:271-279 fitZoom „auto“ ≤ 100 % po strani koja se čita |
| 22 | SPEC | 2. Otvaranje i čitanje: % iz liste procenta (dole desno) → odmah vraća na 100%. Ctrl+plus | SPECIFICATION.md:40 | OK | [svez-2] 100% iz liste procenta, Ctrl+plus/minus/0 rade |
| 23 | SPEC | 2. Otvaranje i čitanje: Pretraga (Ctrl+F, F3 sledeće) → pogoci istaknuti; pogodak se posta | SPECIFICATION.md:41 | OK | [dokumentacija-status] app.js:1704 Ctrl+F, :1710 F3, :531-545 gotoHit centrira |
| 24 | SPEC | 2. Otvaranje i čitanje: Leva kolona: desni klik na stranu → Copy page as image (puna rezol | SPECIFICATION.md:42 | NALAZ K1 | [korisnik-status] meni sličice radi (Copy 2479×3509 = 300 dpi, Rotate, Move, Delete; uitest prazan), prevlačenje sličica menja redosled; ali klik na sličicu sakrije vrh strane |
| 25 | SPEC | 2. Otvaranje i čitanje: Skenirane strane bez teksta → OCR sam krene u pozadini (srpska lat | SPECIFICATION.md:43 | OK | [dokumentacija-status] main.py:376-386 srp_latn+srp+eng; app.js:576 „Recognizing text x%“ |
| 26 | SPEC | 2. Otvaranje i čitanje: Slučajno zatvoren prozor → pri ponovnom otvaranju sve izmene su tu | SPECIFICATION.md:44 | OK | [dokumentacija-status] app.js persist/restore (localStorage; data/webview appwindow.py:77) |
| 27 | SPEC | 2. Otvaranje i čitanje: Server restartovan (ažuriranje dok je prozor zatvoren) → otvoreni | SPECIFICATION.md:45 | OK | [dokumentacija-status] pdfops.py:31 SESSION_DAYS = 7, :42-49 init_session, :222 CLOSED |
| 28 | SPEC | 2. Otvaranje i čitanje: Dupli klik na reč u PDF-u → izabere celu reč kako stoji u fajlu, i | SPECIFICATION.md:47 | OK | [dokumentacija-status] app.js:372 dblclick bira PDF word |
| 29 | SPEC | 2. Otvaranje i čitanje: Kopiranje označenog teksta → isti znaci kao u fajlu, prelom gde je | SPECIFICATION.md:48 | OK | [dokumentacija-status] app.js:379 copy iz izabranih reči |
| 30 | SPEC | 3. Izmene (Edit): Add text**: klik na stranu → okvir za kucanje. Ništa ne ukucam i kliknem | SPECIFICATION.md:53 | OK | [dokumentacija-status] app.js:949-951 prazan okvir bez koraka, :1149 brisanje praznog |
| 31 | SPEC | 3. Izmene (Edit): Izbor fonta → svi instalirani fontovi, svaki prikazan svojim izgledom; v | SPECIFICATION.md:54 | NALAZ K7 | [korisnik-status] 88 fontova, svaki svojim izgledom, pretraga radi; poslednji fontovi van prozora |
| 32 | SPEC | 3. Izmene (Edit): Edit text** — linija izabrana pa ostavljena bez promene (ni teksta ni iz | SPECIFICATION.md:55 | OK | [dokumentacija-status] app.js:1149 fix bez promene se uklanja |
| 33 | SPEC | 3. Izmene (Edit): Edit text**: klik na postojeći tekst → menja se cela linija, istim (ili | SPECIFICATION.md:56 | OK | [dokumentacija-status] app.js:1100-1103 poruke „…horizontal lines only.“; main.py:220-245 fixtext OCR |
| 34 | SPEC | 3. Izmene (Edit): Highlight**: providan pravougaonik, ispravan i na okrenutim stranama. | SPECIFICATION.md:57 | OK | [dokumentacija-status] AGENTS zamka (pravougaonik umesto anotacije); app.js:602 Highlight |
| 35 | SPEC | 3. Izmene (Edit): Shape**: pravougaonik, elipsa, linija, strelica; boja, debljina, ispuna. | SPECIFICATION.md:58 | OK | [dokumentacija-status] app.js:677 Rectangle/Ellipse/Line/Arrow |
| 36 | SPEC | 3. Izmene (Edit): Image**: ubaci sliku → pomeranje, promena veličine, sečenje (crop), okre | SPECIFICATION.md:59 | OK | [dokumentacija-status] app.js:690-715 crop, flip, behind, opacity, On all pages |
| 37 | SPEC | 3. Izmene (Edit): Fill form**: polja formulara se popunjavaju na strani. | SPECIFICATION.md:60 | OK | [dokumentacija-status] app.js:1170-1180 polja formulara |
| 38 | SPEC | 3. Izmene (Edit): Prvi klik na element ga izabere; klik na već izabran tekst-okvir počinje | SPECIFICATION.md:61 | OK | [dokumentacija-status] app.js:1729 Enter/klik na izabran okvir; AGENTS zamka |
| 39 | SPEC | 3. Izmene (Edit): Esc → poništi izbor. Delete → obriše izabrani element. Strelice → pomera | SPECIFICATION.md:62 | OK | [dokumentacija-status] app.js:1726-1748 Esc/Delete/strelice/Ctrl+C/X/V/D |
| 40 | SPEC | 3. Izmene (Edit): Edge ne nudi „Help me write“ nad poljima i ne pokazuje svoj meni nad ozn | SPECIFICATION.md:63 | NE MOŽE samo Edge / WebView2 | Mirko: u Edit klikni u tekst-okvir i označi tekst na strani → nema „Help me write“ ni Edge mini menija → ako se pojavi, snimak. [korisnik-status] |
| 41 | SPEC | 4. Strane (Pages): Prevlačenje → novi redosled. Okretanje, brisanje, izdvajanje u novi PDF | SPECIFICATION.md:67 | OK | [dokumentacija-status] index.html:133-141 Add/Rotate/Extract/Split/Delete; main.py:332-346 split sa rezervom |
| 42 | SPEC | 4. Strane (Pages): Ctrl+A → izabere sve strane. | SPECIFICATION.md:68 | OK | [dokumentacija-status] app.js:1721 Ctrl+A u Pages |
| 43 | SPEC | 5. Undo / Redo: Dugmad su levo u zaglavlju, odmah posle Open. Ctrl+Z / Ctrl+Y (ili Ctrl+Sh | SPECIFICATION.md:72 | OK | [dokumentacija-status] index.html:18-21 Open / Undo Redo; app.js:1717-1718 |
| 44 | SPEC | 5. Undo / Redo: Važe za **sve**: izmene na strani, brisanje i premeštanje strana, okretanj | SPECIFICATION.md:73 | OK | [dokumentacija-status] app.js:456-459,1175 commit() pre svake promene strana/formulara |
| 45 | SPEC | 6. Čuvanje i štampa: Save je aktivno samo kad dokument ima izmene (ili je nov, još nesačuv | SPECIFICATION.md:77 | NALAZ K5 | [korisnik-status] dugme se pali/gasi ispravno (s2), ali Ctrl+S bez izmena upisuje i pravi rezervu |
| 46 | SPEC | 6. Čuvanje i štampa: Ctrl+S / Save → upiše se u isti fajl; prethodna verzija ide u rezervu | SPECIFICATION.md:78 | OK | [dokumentacija-status] main.py:300-317, backup_keep 20 (main.py:40); Save as app.js:1667 |
| 47 | SPEC | 6. Čuvanje i štampa: Štampa (Ctrl+P) → sopstveni prozor u app: štampač, strane, broj kopij | SPECIFICATION.md:79 | NALAZ K3 | [korisnik-status] prozor Print u app sa lažnim štampačima: izbor štampača (uitest prazan), strane, kopije, boja, obostrano, uklopi, 2 po listu; greška štampača → poruka; Cancel ne štampa; dvoklik / Ctrl+P → dve štampe. Prava štampa: Mirko proba na Windows-u. |
| 48 | SPEC | 6. Čuvanje i štampa: Štampa → „Printer settings“ → prozor drajvera štampača (preseti, papi | SPECIFICATION.md:80 | NE MOŽE prozor drajvera (Windows) | Mirko: Print → Printer settings → prozor drajvera ispred PDFactory, OK → dugme „Printer settings (custom)“, boja/obostrano nestanu, štampa sa presetom → ako ne, snimak. (Deo u app proveren: s6 `driver btn: Printer settings (custom)`, boja i obostrano sakriveni.) [korisnik-status] |
| 49 | SPEC | 7. Settings: Appearance**: tamna / svetla tema. | SPECIFICATION.md:84 | OK | [dokumentacija-status] app.js:1450-1452 |
| 50 | SPEC | 7. Settings: Windows**: start sa Windows-om (prekidač), podrazumevani program (stanje + du | SPECIFICATION.md:85 | OK | [dokumentacija-status] app.js:1454-1465 (+ Keep in tray, opisan u SPEC 1) |
| 51 | SPEC | 7. Settings: Log**: veličina, „Show log“ otvara dnevnik u posebnom prozoru (filter, samo p | SPECIFICATION.md:86 | NALAZ K4 | [korisnik-status] veličina, Show log u posebnom dijalogu (filter 56→19, Problems only), brisanje sa potvrdom; Esc u Log-u zatvara i Settings |
| 52 | SPEC | 7. Settings: About**: kako app radi, „Made by Mirko with Claude Opus 5.5 (Anthropic)“, isp | SPECIFICATION.md:87 | OK | [dokumentacija-status] app.js:1478-1496 (tekst kaže „Mirko Rudić“ — sitnica) |
| 53 | SPEC | 7. Settings: Version**: ispod verzije stanje poslednje provere (automatske ili ručne): „Up | SPECIFICATION.md:88 | NALAZ D3 | [dokumentacija-status] app.js:1507 dugme „Update now“, SPEC kaže „Update to X“; ostalo (Up to date/Check failed/Updated:) app.js:1510-1512, 1801 |
| 54 | SPEC | 7. Settings: Uninstall** (poslednji deo): potvrda → instalirana kopija se ukloni cela (PDF | SPECIFICATION.md:89 | OK | [dokumentacija-status] app.js:1629-1637, winsetup.py:516-534 |
| 55 | SPEC | 7. Settings: Nema liste prečica ni OCR podešavanja. | SPECIFICATION.md:90 | OK | [dokumentacija-status] nema OCR/prečica u settingsDlg (app.js:1441-1547) |
| 56 | SPEC | 7. Settings: Sadržaj podešavanja i drugih prozora se ne pomera bočno (ni mišem, ni prevlač | SPECIFICATION.md:91 | OK | [dokumentacija-status] app.js:1434, app.css:211, base.css:16-17 |
| 57 | SPEC | 8. Ažuriranje (bez klikanja): Nova verzija se sama pronađe (na startu i svakog sata) i tih | SPECIFICATION.md:95 | NE MOŽE GitHub Releases + Windows | Mirko: posle sledeće objave ostavi app otvorenu sat vremena → Settings → Version pokaže „New version X“ bez trake → ako ne, pošalji dnevnik. [korisnik-status] |
| 58 | SPEC | 8. Ažuriranje (bez klikanja): Instalira se sama kad nijedan prozor app nije otvoren (npr. | SPECIFICATION.md:96 | NE MOŽE tiho ažuriranje (Windows) | Mirko: app samo pored sata (bez prozora) kad izađe nova verzija → posle ~1 h Settings pokazuje novu verziju, a ugašen prozor nije zatvaran → ako ne, pošalji data\updates\setup.log. [korisnik-status] |
| 59 | SPEC | 8. Ažuriranje (bez klikanja): Settings → Version: „New version X · installs by itself when | SPECIFICATION.md:97 | NALAZ D4 | [dokumentacija-status] tekst app.js:1511 i dugme :1507 odgovaraju; „prozor ostaje“ ne važi za sopstveni prozor (PDFactory.pyw:367) |
| 60 | SPEC | 8. Ažuriranje (bez klikanja): Nema interneta → ništa se ne prikazuje, nema greške. | SPECIFICATION.md:98 | OK | [dokumentacija-status] main.py:536-540 greška samo u dnevnik; UI samo „Check failed“ u Settings (SPEC 7) |
| 61 | SPEC | 9. Izgled: Zaglavlje: levo Open / Undo Redo; sredina Read / Edit / Pages; desno Save, Prin | SPECIFICATION.md:102 | OK | [dokumentacija-status] index.html:16-35 |
| 62 | SPEC | 9. Izgled: Crvena boja (Acrobat stil), simetrično i poravnato. UI na engleskom, brojevi `1 | SPECIFICATION.md:103 | OK | [dokumentacija-status] app.js:28 formatNumber (en) |
| 63 | SPEC | 9. Izgled: Quit iz app ili ikonice pored sata pita u dijalogu app (P4); sa izmenjenim doku | SPECIFICATION.md:104 | NALAZ K2 | [korisnik-status] dugme Quit bez izmena gasi bez pitanja; sa izmenama Cancel / Don't save / Save rade (s10b: shutdown, prazan radni prostor; Save upisuje; otkazan Save as ostavlja app) |
| 64 | SPEC | 2. Otvaranje i čitanje: Dugme 100% pored − i + → odmah vraća na 100%. Ctrl+plus / Ctrl+min | dopisano | NALAZ D1 | [dokumentacija-status] dugme 100 % (`#z100`) uklonjeno u 0.6.11 (commit 74034ed); Ctrl+0/+/− postoje app.js:1707-1709 |

## Varijanta (8)

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 65 | Varijanta | Širina prozora 390 / 1024 / 1280+ px |  | NALAZ K6 | [korisnik-status] 1024 i 1280/1600 čisti (uitest prazan, bez bočnog skrola); 390 preklopi |
| 66 | Varijanta | Tamna i svetla tema |  | OK | [korisnik-status] s6/s7/s9: svetla i tamna tema u glavnom prozoru, Settings, početnom ekranu (snimci s6_settings*, s6_light_main, s7_recent) |
| 67 | Varijanta | Prazno stanje (prvo pokretanje, bez podataka) i puno stanje (mnogo stavki, dugačka imena) |  | NALAZ K9 | [korisnik-status] prazno stanje (početni ekran, prazan Recent) OK; puno stanje: dugačko ime u Recent izlazi van prozora (K9), 8 kartica — aktivna van vidljivog dela (K11) |
| 68 | Varijanta | Stari podaci (projekat / podešavanja iz prethodne verzije) posle ažuriranja |  | OK | [korisnik-status] s11: stari ključ `pdfabrika.ws` → 8 dokumenata vraćeno, stari ključ obrisan; stari settings.json dopunjen ključevima (DEFAULTS) |
| 69 | Varijanta | Spoljni servis nije povezan / ne odgovara / vrati grešku |  | OK | [korisnik-status] ažuriranje bez odgovora → „Check failed“; server ugašen → dijalozi rade, server ponovo → prozor nastavi (s9) |
| 70 | Varijanta | Osvežavanje strane i restart app usred posla (stanje se vrati, ništa se ne izgubi ni ne ponovi) |  | OK | [korisnik-status] s2 (osvežavanje usred izmena → sve vraćeno, dirty True), s9 (restart servera, zatvoren prozor) |
| 71 | Varijanta | Dva zahteva istovremeno (dvoklik, dva prozora, dva posla odjednom) |  | NALAZ K3 | [korisnik-status] dvoklik Print/Settings → dva dijaloga, dve štampe; dvostruki Ctrl+S → jedan ispravan fajl (s6b) |
| 72 | Varijanta | Redosled van očekivanog (korisnik odobri / klikne pre nego što prethodni korak završi) |  | NALAZ K3 | [korisnik-status] Ctrl+P / Ctrl+S / Ctrl+O dok je dijalog otvoren rade ispod njega; Save as otkazan pri gašenju ostavlja app (OK) |
| 73 | Varijanta | Strana sa ugrađenom rotacijom / okrenuta u Pages | dopisano | OK | [korisnik-status] s8: poruke za Edit text, isticanje na tačnom mestu |
| 74 | Varijanta | Fajl bez putanje (prevučen / novi) | dopisano | OK | [korisnik-status] s7: Save aktivno odmah; s10b: Save pri gašenju → otkazan Save as ostavlja app |

## Ruta (48)

Za svaki red: pogrešan ili prazan ulaz, nepostojeći id, ponovljen poziv, tuđa stranica (F9).

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 75 | Ruta | GET / | app/main.py:87 | OK | [logika-status] GET / 200; tema iz settings samo dark/light (rute.py) |
| 76 | Ruta | GET /static/{name} | app/main.py:99 | OK | [logika-status] /static/..%2Fmain.py → 404, nepostojeći → 404 |
| 77 | Ruta | GET /favicon.ico | app/main.py:107 | OK | [logika-status] 200 ikonica |
| 78 | Ruta | GET /logo.png | app/main.py:112 | OK | [logika-status] 200 PNG |
| 79 | Ruta | GET /health | app/main.py:117 | OK | [logika-status] {"app":"pdfactory","version":"0.6.12","pid"} |
| 80 | Ruta | POST /api/open | app/main.py:135 | NALAZ L1 | [logika-status] prazno/[] → docs []; nepostojeći/nije PDF → 400 sa porukom; odsečen PDF → 500 generička poruka i izvor ostaje otvoren (L1); folder/string umesto liste → 500 (L9); dobar+loš → greška, dobar ostaje otvoren bez prikaza |
| 81 | Ruta | POST /api/pick-open | app/main.py:146 | OK | [logika-status] lažni dijalog: 2 fajla (PDF + slika) otvorena; otkazano → {"docs": []} (stampa.py) |
| 82 | Ruta | POST /api/upload | app/main.py:154 | NALAZ L9 | [logika-status] prazan → 400 „not a PDF“; slika → PDF sa needsOcr; pokvaren PNG → 500 generička poruka |
| 83 | Ruta | POST /api/open-external | app/main.py:161 | OK | [logika-status] upis u INBOX; bez "path" → 500 (samo pokretač zove, uvek sa path; L9) |
| 84 | Ruta | GET /api/inbox | app/main.py:172 | NALAZ B1 | [bezbednost-status] cross-site 200, menja DIRTY / SEEN / prazni INBOX |
| 85 | Ruta | GET /api/recent | app/main.py:195 | OK | [logika-status] samo postojeći fajlovi; recent pogrešnog oblika → 500 (L8) |
| 86 | Ruta | POST /api/close/{src_id} | app/main.py:201 | OK | [logika-status] nepostojeći/ponovljen → ok; zatvoren id se ne vraća iz sesije (400, restart_sesija.py) |
| 87 | Ruta | GET /api/src/{src_id} | app/main.py:207 | OK | [logika-status] nepostojeći → 400 „no longer open“; ../ → 404 |
| 88 | Ruta | GET /api/src/{src_id}/page/{n}.png | app/main.py:212 | NALAZ L9 | [logika-status] strana 999 → 500 + traceback; -1 → poslednja strana; w=abc → 422; w ograničen 40–4000; zahtevi posle close → 500 + ERROR u dnevniku (trka_close.py, server ne pada) |
| 89 | Ruta | GET /api/src/{src_id}/page/{n}/text | app/main.py:218 | NALAZ L9 | [logika-status] strana 999 → 500 |
| 90 | Ruta | GET /api/src/{src_id}/page/{n}/fixtext | app/main.py:223 | OK | [logika-status] prazan/obrnut/van strane pravougaonik → vraća tekst iz PDF-a (source pdf), bez pada; bez koordinata 422 |
| 91 | Ruta | GET /api/src/{src_id}/page/{n}/forms | app/main.py:251 | NALAZ L9 | [logika-status] strana 999 → 500 |
| 92 | Ruta | GET /api/src/{src_id}/search | app/main.py:256 | OK | [logika-status] bez q 422, razmak → [], 6200 pogodaka vraćeno (prekid posle 2000 po strani) |
| 93 | Ruta | POST /api/image | app/main.py:263 | OK | [logika-status] loša slika → 400 „can't be opened“ |
| 94 | Ruta | GET /api/image/{iid} | app/main.py:276 | OK | [logika-status] nepostojeća → 404; ../ → 404; posle pada servera slika se učitava iz data/session (200) |
| 95 | Ruta | GET /api/fonts | app/main.py:284 | OK | [logika-status] lista fontova (88 porodica) |
| 96 | Ruta | GET /api/font | app/main.py:289 | OK | [logika-status] nepostojeći → 404 |
| 97 | Ruta | POST /api/save | app/main.py:303 | NALAZ L4 | [logika-status] bez items → 400; nepostojeći src → 400; .txt → .pdf; pun disk / nepostojeći folder → 500 generička i ostaje .pfsave (L4); posle pada servera čuvanje radi (restart_sesija.py) |
| 98 | Ruta | POST /api/extract | app/main.py:323 | OK | [logika-status] lažni dijalog → izdvojena strana sačuvana; bez rezerve (Windows dijalog pita za prepis, OFN_OVERWRITEPROMPT) |
| 99 | Ruta | POST /api/split | app/main.py:335 | OK | [logika-status] delovi upisani, postojeći ide u rezervu (test_qa_api); prazan deo u sredini → 400 posle upisa prvog dela (UI ne šalje prazan deo — napomena) |
| 100 | Ruta | POST /api/compose-preview | app/main.py:352 | OK | [logika-status] radi; ruta se ne koristi iz UI (svaki poziv pravi nov izvor koji se ne zatvara — napomena) |
| 101 | Ruta | POST /api/show-in-folder | app/main.py:361 | NE MOŽE Windows Explorer | Mirko: otvori PDF → meni pored imena fajla → „Show in folder“ → Explorer se otvori sa označenim fajlom → ako ne, pošalji snimak ekrana i data\logs\pdfactory_<datum>.log [logika-status] |
| 102 | Ruta | GET /api/ocr/info | app/main.py:373 | OK | [logika-status] tessdata + jezici |
| 103 | Ruta | POST /api/ocr/{src_id} | app/main.py:379 | OK | [logika-status] 3 istovremena zahteva → jedan sloj (20/20 „Scanned“, trka_ocr.py); nepostojeći id → {"ok":true} pa status 400 (napomena) |
| 104 | Ruta | GET /api/ocr/{src_id}/status | app/main.py:392 | OK | [logika-status] pre OCR {"state":"nema"}; nepostojeći → 400; posle → gotovo, added 3 |
| 105 | Ruta | GET /api/printers | app/main.py:400 | OK | [logika-status] lažni printing: podrazumevani = poslednji izabran (Epson) (stampa.py) |
| 106 | Ruta | POST /api/print/properties | app/main.py:411 | NE MOŽE prozor drajvera (Windows) | Mirko: Ctrl+P → „Printer settings“ → otvori se prozor drajvera ispred PDFactory, posle OK piše „Printer settings (custom)“ → ako ne, pošalji snimak i dnevnik [logika-status] |
| 107 | Ruta | POST /api/print | app/main.py:424 | OK | [logika-status] lažni printing: ''/2-3/5-/1,1/1-3 sa 2 po listu tačno; 3-1 → „No pages selected“; 0/99/abc → poruka; perSheet='x' → 500 (UI šalje 1/2) |
| 108 | Ruta | GET /api/print/{job} | app/main.py:446 | OK | [logika-status] nepoznat posao → {"state":"nema"} |
| 109 | Ruta | GET /api/settings | app/main.py:453 | OK | [logika-status] 200; pogrešan oblik settings.json → 500 (L8) |
| 110 | Ruta | POST /api/settings | app/main.py:464 | NALAZ L5 | [logika-status] tema samo dark/light, close_to_tray bool; istovremen upis gubi izmenu (L5); tessdata ne-string trajno obara (L8) |
| 111 | Ruta | GET /api/default-check | app/main.py:480 | NALAZ B1 | [bezbednost-status] cross-site 200; na Windows-u upis u registar (`keep_adobe_off`), menja `was_default`, briše `ask_default` |
| 112 | Ruta | POST /api/default-ask-done | app/main.py:504 | OK | [logika-status] briše ask_default, ponovljen poziv ok |
| 113 | Ruta | POST /api/default-app | app/main.py:510 | NE MOŽE Windows „Open with“ | Mirko: klik na traku „Make default“ → Windows prozor „How do you want to open…“ → izaberi PDFactory → traka nestane → ako ne, pošalji dnevnik [logika-status] |
| 114 | Ruta | GET /api/log | app/main.py:516 | NALAZ L9 | [logika-status] days=0 → []; abc → 422; days=10^9 → 500 |
| 115 | Ruta | POST /api/log/delete | app/main.py:521 | NALAZ L9 | [logika-status] days='abc' → 500 (UI šalje 30) |
| 116 | Ruta | GET /api/update | app/main.py:533 | NALAZ B1 | [bezbednost-status] cross-site 200, pokreće `git fetch` / GitHub API |
| 117 | Ruta | POST /api/update | app/main.py:555 | OK | [logika-status] instalirana: preuzme i pokrene Setup, hard_exit; 404/odsečeno → poruka, ništa pokrenuto; git: pull + restart (git_upd.py); pip greška se ignoriše (L7) |
| 118 | Ruta | POST /api/show | app/main.py:720 | OK | [logika-status] bez sopstvenog prozora → {"ok":false} |
| 119 | Ruta | GET /api/start | app/main.py:729 | NALAZ B1 | [bezbednost-status] cross-site 200, briše `data/clear_ws` |
| 120 | Ruta | POST /api/shutdown | app/main.py:743 | OK | [logika-status] proces izađe (0), data/tmp ispražnjen, red „shutdown pid“ u dnevniku (gasenje.py) |
| 121 | Ruta | POST /api/uninstall | app/main.py:749 | NALAZ L2 | [logika-status] 500 AttributeError 'Body' object has no attribute 'get'; app ostaje upaljena |
| 122 | Ruta | POST /api/ugasi | app/main.py:758 | NALAZ L2 | [logika-status] isto: 500, app se ne gasi |
| 123 | Ruta | POST /api/open, /api/pick-open, /api/upload, /api/open-external, /api/close/{id}, /api/image | dopisano | OK | [bezbednost-status] 403 × 8 varijanti |
| 124 | Ruta | POST /api/save, /api/extract, /api/split, /api/compose-preview, /api/show-in-folder, /api/ocr/{id} | dopisano | OK | [bezbednost-status] 403 × 8 varijanti |
| 125 | Ruta | POST /api/print/properties, /api/print, /api/settings, /api/default-ask-done, /api/default-app, /api/log/delete | dopisano | OK | [bezbednost-status] 403 × 8 varijanti |
| 126 | Ruta | POST /api/update, /api/show, /api/shutdown, /api/uninstall, /api/ugasi | dopisano | OK | [bezbednost-status] 403 × 8 varijanti |
| 127 | Ruta | ostale GET (render, text, search, fonts, log, settings, recent…) | dopisano | OK | [bezbednost-status] samo čitanje; tuđa stranica ne može da pročita odgovor (nema CORS), tuđ Host 403 |
| 128 | Ruta | Više pokretača odjednom (dvoklik na više PDF-ova, app ugašena) | dopisano | NALAZ L3 | [logika-status] 3 prozora |
| 129 | Ruta | Zatvaranje dokumenta dok traju render zahtevi | dopisano | OK | [logika-status] server ne pada, 8/8 krugova |
| 130 | Ruta | Oštećen PDF dvoklikom | dopisano | NALAZ L1 | [logika-status] tiho ništa |

## Kontrola (8)

Za svaki red: vidljiva i klikabilna (uitest.covered), radi, posle klika stanje sačuvano i posle osvežavanja.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 131 | Kontrola | dugme „$“ (app.js) | app/static/app.js:218 | OK | [korisnik-status] kartice (`$` dugme, app.js:218): klik menja dokument, X zatvara, dirty tačka; uitest prazan za 1 kartica (vidi K11 za mnogo) |
| 132 | Kontrola | input ? (app.js) | app/static/app.js:722 | OK | [korisnik-status] s11: stepper (veličina fonta) ukucano 18 → važi, uitest prazan |
| 133 | Kontrola | input/checkbox ? (app.js) | app/static/app.js:742 | OK | [korisnik-status] s11: Keep proportions / On all pages menjaju objekat i ostaju posle osvežavanja |
| 134 | Kontrola | dugme „More“ (app.js) | app/static/app.js:1485 | OK | [korisnik-status] s6: More ↔ Less prikazuje licence |
| 135 | Kontrola | dugme „Restore“ (app.js) | app/static/app.js:1593 | OK | [korisnik-status] s10: Restore zove podrazumevani i traka nestane |
| 136 | Kontrola | input q (index.html) | app/static/index.html:119 | OK | [korisnik-status] s1: pretraga Enter / Shift / F3 / Esc |
| 137 | Kontrola | input/range zSlide (index.html) | app/static/index.html:154 | OK | [korisnik-status] s1: klizač 0 → 25%, 1000 → 400% |
| 138 | Kontrola | input/file fileImg (index.html) | app/static/index.html:159 | OK | [korisnik-status] s2/s11: izbor slike preko file input-a, slika ubačena |
| 139 | Kontrola | Lista zuma (`#zVal`) | dopisano | OK | [korisnik-status] s1: stavke vidljive (uitest prazan), 200% primenjen |
| 140 | Kontrola | Meni Save (`#bSaveMenu`) | dopisano | OK | [korisnik-status] s11: Save as… / Show in folder, uitest prazan |
| 141 | Kontrola | Lista fontova | dopisano | NALAZ K7 | [korisnik-status] poslednje stavke van prozora |
| 142 | Kontrola | Navigacija PageDown/PageUp/Home/End | dopisano | NALAZ K1 | [korisnik-status] vrh strane sakriven |

## Dijalog (9)

Za svaki red: otvara se, Cancel ne menja ništa, OK radi, Esc, ništa ga ne pokriva.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 143 | Dijalog | vd.confirm „“${d.name}” has unsaved changes. Close without sav“ | app/static/app.js:120 | OK | [korisnik-status] s6: „“dlg.pdf” has unsaved changes. Close without saving?“, Esc ne zatvara dokument, uitest prazan |
| 144 | Dijalog | vd.confirm „Split into ${parts.length} files?“ | app/static/app.js:1334 | OK | [korisnik-status] s5: „Split into 3 files?“, Esc ne deli, Split pravi fajlove |
| 145 | Dijalog | vd.confirm „Delete log entries older than 30 days?“ | app/static/app.js:1474 | NALAZ K4 | [korisnik-status] potvrda se otvara i Delete radi; Esc zatvara i Settings |
| 146 | Dijalog | vd.confirm „There are unsaved changes. Update now?“ | app/static/app.js:1563 | OK | [korisnik-status] s10: „There are unsaved changes. Update now?“, Cancel ne ažurira |
| 147 | Dijalog | vd.confirm „Uninstall PDFactory?\n${what}“ | app/static/app.js:1633 | OK | [korisnik-status] s6: „Uninstall PDFactory?…“, Cancel ne zove /api/uninstall |
| 148 | Dijalog | vd.confirm „Quit PDFactory?“ | app/static/app.js:1655 | NALAZ K2 | [korisnik-status] „Quit PDFactory?“ se prikazuje samo iz ikonice pored sata (`quit(false)`), nikad iz dugmeta Quit |
| 149 | Dijalog | vd.confirm „Obrisati projekat?“ | app/static/dialog.js:3 | OK | [korisnik-status] ne postoji u app: primer u komentaru dialog.js:3 |
| 150 | Dijalog | vd.prompt „Naziv“ | app/static/dialog.js:5 | OK | [korisnik-status] ne postoji u app: primer u komentaru dialog.js:5 (vd.prompt se ne koristi) |
| 151 | Dijalog | vd.choose „Obrada traje.“ | app/static/dialog.js:6 | OK | [korisnik-status] ne postoji u app: primer u komentaru dialog.js:6 (vd.choose se ne koristi) |
| 152 | Dijalog | Print (modal „Print“, app.js:1370) | dopisano | NALAZ K3,K8 | [korisnik-status] izbor štampača vidljiv i iz dijaloga (MISSES 03.12 proveren), dupliranje i margina dugmeta |
| 153 | Dijalog | Settings (modal) na 390 px | dopisano | NALAZ K6 | [korisnik-status] „Uninstall“ van prozora, „Check for updates“ pokriven |
| 154 | Dijalog | Default PDF app (checkDefault `ask`) | dopisano | OK | [korisnik-status] s10: tekst + Not now / Choose, uitest prazan |
| 155 | Dijalog | Log (modal „Log“) | dopisano | NALAZ K4 | [korisnik-status] filter i Problems only rade; Esc zatvara i roditelja |
| 156 | Dijalog | Quit sa izmenama („Save changes to …?“) | dopisano | OK | [korisnik-status] s6/s10b: Cancel / Don't save / Save |

## Upis (25)

Za svaki red: atomski (tmp + os.replace), pokvaren fajl pri čitanju, istovremeni upis, svi putevi upisa čuvaju sva polja.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 157 | Upis | PDFactory.pyw:130 tmp.write_text(json.dumps(d), encoding="utf-8") | PDFactory.pyw:130 | OK | [logika-status] edge_prefs: tmp + os.replace, ostala polja sačuvana (edgeprefs.py) |
| 158 | Upis | PDFactory.pyw:131 os.replace(tmp, f) | PDFactory.pyw:131 | OK | [logika-status] pokvaren Preferences → ne dira se (upozorenje u dnevniku); nema fajla → napravi |
| 159 | Upis | PDFactory.pyw:395 (DATA / "ask_default").write_text("1", encoding="utf-8") | PDFactory.pyw:395 | OK | [logika-status] marker (sadržaj nebitan); potrošnja kroz default-check/default-ask-done proverena |
| 160 | Upis | PDFactory.pyw:407 (DATA / "ask_default").write_text("1", encoding="utf-8") | PDFactory.pyw:407 | OK | [logika-status] isto kao #136 (--want-default) |
| 161 | Upis | app/applog.py:81 crash = open(_dir / "crash.log", "a", encoding="utf-8") | app/applog.py:81 | OK | [logika-status] crash.log se samo dopisuje (faulthandler), nema čitanja |
| 162 | Upis | app/fonts.py:89 _cache.write_text(json.dumps({"stamp": stamp, "families": _f | app/fonts.py:89 | OK | [logika-status] nije atomski, ali odsečen keš → ponovno skeniranje (88 porodica, fonts_cache.py); JSON drugog oblika (lista/null) obara nit fontova — samo ručno pokvaren fajl (napomena) |
| 163 | Upis | app/main.py:701 (DATA / "clear_ws").write_text("1", encoding="utf-8") | app/main.py:701 | OK | [logika-status] clear_ws: start ga potroši tačno jednom |
| 164 | Upis | app/main.py:715 (DATA / "clear_ws").write_text("1", encoding="utf-8") | app/main.py:715 | OK | [logika-status] clear_ws: start ga potroši tačno jednom |
| 165 | Upis | app/pdfops.py:81 tmp.write_bytes(data) | app/pdfops.py:81 | OK | [logika-status] .part pa replace; posle kill -9 servera izvor i slika rade (restart_sesija.py) |
| 166 | Upis | app/pdfops.py:82 os.replace(tmp, SESSION / name) | app/pdfops.py:82 | OK | [logika-status] isto; zatvoren id se ne vraća iz kopije |
| 167 | Upis | app/pdfops.py:626 os.replace(tmp, t) | app/pdfops.py:626 | NALAZ L4 | [logika-status] atomski, ali na grešci MuPDF-a (pun disk, nema foldera) ostaje <ime>.pdf.pfsave 300 KB pored korisnikovog fajla |
| 168 | Upis | app/runlock.py:61 self.path.write_text(f"pid={os.getpid()}\ntime={datetime.now | app/runlock.py:61 | OK | [logika-status] runlock se nigde ne koristi (nema zaštite od dva pokretanja, vidi L3) |
| 169 | Upis | app/selfupdate.py:73 with urllib.request.urlopen(req, timeout=60) as r, open(part | app/selfupdate.py:73 | OK | [logika-status] odsečeno sa/bez Content-Length i 404 → .part obrisan, ništa se ne pokreće |
| 170 | Upis | app/selfupdate.py:87 os.replace(part, dst) | app/selfupdate.py:87 | OK | [logika-status] replace tek posle provere veličine |
| 171 | Upis | app/settings.py:55 tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), | app/settings.py:55 | NALAZ L5 | [logika-status] atomski i pokvaren JSON → .broken.json, ali istovremen upis gubi izmenu (48/2000) i JSON drugog oblika obara sve (L8) |
| 172 | Upis | app/settings.py:56 os.replace(tmp, _path) # atomic: a crash never leaves half | app/settings.py:56 | NALAZ L8 | [logika-status] os.replace atomski; vidi L5/L8 |
| 173 | Upis | app/winsetup.py:73 os.replace(dst, old) # a running .exe can't be overwritt | app/winsetup.py:73 | NE MOŽE Windows | Mirko: posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status] |
| 174 | Upis | app/winsetup.py:74 os.replace(tmp, dst) | app/winsetup.py:74 | NE MOŽE Windows | Mirko: posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status] isto kao #150 |
| 175 | Upis | app/winsetup.py:79 ok_flag.write_text(stamp) | app/winsetup.py:79 | NE MOŽE Windows | Mirko: posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status] isto kao #150 (PDFactory.ok pored PDFactory.exe) |
| 176 | Upis | app/winsetup.py:115 f.write_text(script, encoding="utf-8-sig") | app/winsetup.py:115 | NE MOŽE Windows PowerShell | Mirko: Settings → Windows → uključi pa isključi „Start with Windows“ → prečica se pojavi/nestane u shell:startup → ako ne, pošalji dnevnik (red „powershell“) [logika-status] |
| 177 | Upis | app/winsetup.py:210 (APP_DIR / "data" / "ask_default").write_text("1", encoding= | app/winsetup.py:210 | NE MOŽE Windows registar | Mirko: samo ako je postojala kopija pre 0.4.0 — posle starta app jednom pita za podrazumevani program → ako ne, pošalji dnevnik [logika-status] |
| 178 | Upis | app/winsetup.py:430 f.write_bytes(body if ext == ".pdf" else b"") | app/winsetup.py:430 | NE MOŽE Windows „Open with“ | Mirko: traka „Make default“ → izaberi PDFactory → ne otvori se prazan PDF „choose-default“ (samo prozor napred) → ako se otvori, pošalji snimak [logika-status] |
| 179 | Upis | install.pyw:32 with open(LOG, "a", encoding="utf-8") as f: | install.pyw:32 | NE MOŽE install.pyw (Windows, tkinter) | Mirko: zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status] |
| 180 | Upis | install.pyw:66 with open(LOG, "a", encoding="utf-8") as f: | install.pyw:66 | NE MOŽE install.pyw | Mirko: zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status] isto kao #156 |
| 181 | Upis | install.pyw:153 LOCK.write_text(str(os.getpid())) | install.pyw:153 | NE MOŽE install.pyw | Mirko: dva brza dvoklika na „Install PDFactory.vbs“ → samo jedan prozor instalacije → ako dva, pošalji install.log (provera-pa-upis brave nije atomska, napomena) [logika-status] |
| 182 | Upis | app/main.py:698 (DATA / "clear_ws").write_text("1", encoding="utf-8") | dopisano | OK | [logika-status] clear_ws: start ga potroši tačno jednom |
| 183 | Upis | app/main.py:712 (DATA / "clear_ws").write_text("1", encoding="utf-8") | dopisano | OK | [logika-status] isto (close_decision) |
| 184 | Upis | app/pdfops.py:624 os.replace(tmp, t) | dopisano | NALAZ L4 | [logika-status] atomski, ali na grešci MuPDF-a (pun disk, nema foldera) ostaje <ime>.pdf.pfsave 300 KB pored korisnikovog fajla |
| 185 | Upis | settings.theme — putevi: POST /api/settings | dopisano | OK | [logika-status] jedini put; trka L5 |
| 186 | Upis | settings.close_to_tray — POST /api/settings | dopisano | OK | [logika-status] bool |
| 187 | Upis | settings.recent / last_dir — open, pick-open, inbox, save | dopisano | OK | [logika-status] svi kroz _remember; trka L5 |
| 188 | Upis | settings.last_printer — /api/print | dopisano | OK | [logika-status] stampa.py |
| 189 | Upis | settings.was_default — /api/default-check | dopisano | OK | [logika-status] _watch_default samo čita |
| 190 | Upis | data/session — open, upload, slika, OCR, close, pad servera | dopisano | OK | [logika-status] restart_sesija.py, trka_ocr.py |

## Spolja (22)

Za svaki red: uspeh, greška, sporo / timeout, neočekivan oblik odgovora; za Claude i katalog odgovora iz QUALITY_ASSURANCE.md.

| # | Vrsta | Stavka | Mesto | Status | Dokaz / nalaz |
|---|---|---|---|---|---|
| 191 | Spolja | PDFactory.pyw:45 with urllib.request.urlopen(URL + "health", timeout=1.5) as | PDFactory.pyw:45 | OK | [logika-status] drugi app na portu / ne-JSON / sporo → None; pod OCR-om /health ume da kasni >1,5 s (health_load2.py: 2 TIMEOUT na 20) → vidi L3 |
| 192 | Spolja | PDFactory.pyw:53 req = urllib.request.Request(URL + path, data=json.dumps(bod | PDFactory.pyw:53 | OK | [logika-status] hladan start sa fajlom bez keša fontova ×2: open-external prošao, bez pada pokretača |
| 193 | Spolja | PDFactory.pyw:55 with urllib.request.urlopen(req, timeout=timeout) as r: | PDFactory.pyw:55 | OK | [logika-status] isto |
| 194 | Spolja | PDFactory.pyw:144 subprocess.Popen([exe, f"--app={URL}", f"--user-data-dir={DA | PDFactory.pyw:144 | NE MOŽE Edge (Windows) | Mirko: pokreni sa --edge → otvori se Edge prozor bez menija pregledača → ako ne, pošalji dnevnik [logika-status] |
| 195 | Spolja | PDFactory.pyw:226 subprocess.Popen([exe, path]) | PDFactory.pyw:226 | NE MOŽE Windows | Mirko: ugasi app, preimenuj privremeno app\main.py, dvoklik na PDF → PDF se otvori u Edge-u → vrati ime; ako ne, pošalji dnevnik (red „server did not start“) [logika-status] |
| 196 | Spolja | PDFactory.pyw:245 with urllib.request.urlopen(URL + "health", timeout=1.5): | PDFactory.pyw:245 | OK | [logika-status] restart (update.restart) na Linux-u: stari ugašen, nov server diže (napomena: port_free na Linux-u čeka 15 s zbog TIME_WAIT) |
| 197 | Spolja | PDFactory.pyw:282 subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture | PDFactory.pyw:282 | NE MOŽE Windows taskkill | Mirko: Settings → Version → Update na git kopiji → app se vrati za <20 s → ako ne, pošalji dnevnik (redovi „port … still taken“, „did not stop“) [logika-status] |
| 198 | Spolja | app/selfupdate.py:31 req = urllib.request.Request(API, headers={"Accept": "applic | app/selfupdate.py:31 | NALAZ L6 | [logika-status] katalog: neočekivan oblik → izuzetak nije uhvaćen |
| 199 | Spolja | app/selfupdate.py:32 with urllib.request.urlopen(req, timeout=10) as r: | app/selfupdate.py:32 | OK | [logika-status] mrežne greške, 500, 403, prazno, pokvaren/odsečen JSON, sporo (timeout 10 s) → {"ok":false} |
| 200 | Spolja | app/selfupdate.py:72 req = urllib.request.Request(_latest["url"], headers={"User- | app/selfupdate.py:72 | OK | [logika-status] preuzimanje: ispravno, 404, odsečeno sa/bez dužine |
| 201 | Spolja | app/selfupdate.py:73 with urllib.request.urlopen(req, timeout=60) as r, open(part | app/selfupdate.py:73 | OK | [logika-status] isto |
| 202 | Spolja | app/selfupdate.py:113 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags | app/selfupdate.py:113 | NE MOŽE Windows Setup | Mirko: instalirana kopija → Update → app se sama vrati na novu verziju za ~1 min → ako ne, pošalji data\updates\setup.log [logika-status] |
| 203 | Spolja | app/selfupdate.py:115 subprocess.Popen(args, cwd=str(app_dir), creationflags=flags | app/selfupdate.py:115 | NE MOŽE Windows | Mirko: instalirana kopija → Update → app se sama vrati na novu verziju za ~1 min → ako ne, pošalji data\updates\setup.log [logika-status] isto kao #170 |
| 204 | Spolja | app/update.py:47 r = subprocess.run([exe, *args], cwd=APP_DIR, capture_output | app/update.py:47 | OK | [logika-status] lokalni git (git_upd.py): behind/verzija tačni, ponovljen pull „Already up to date“, divergirano → ok:false sa porukom, bez git-a → RuntimeError uhvaćen u GET |
| 205 | Spolja | app/update.py:84 r = subprocess.run([str(py), "-m", "pip", "install", "-q", " | app/update.py:84 | NALAZ L7 | [logika-status] pip greška → pip_error: true, ali restart ide dalje |
| 206 | Spolja | app/update.py:97 subprocess.Popen([sys.executable, str(APP_DIR / LAUNCHER), " | app/update.py:97 | OK | [logika-status] restart pokretača radi (Linux), nova instanca na portu |
| 207 | Spolja | app/winsetup.py:58 r = subprocess.run([str(tmp), "-c", "import sys,pymupdf;prin | app/winsetup.py:58 | NE MOŽE Windows | Mirko: posle ažuriranja pogledaj Task Manager → proces se zove PDFactory (ne Python) → ako ne, pošalji dnevnik (red „PDFactory.exe“) [logika-status] isto kao #150 |
| 208 | Spolja | app/winsetup.py:117 r = subprocess.run(["powershell", "-NoProfile", "-ExecutionP | app/winsetup.py:117 | NE MOŽE Windows PowerShell | Mirko: Settings → Windows → uključi pa isključi „Start with Windows“ → prečica se pojavi/nestane u shell:startup → ako ne, pošalji dnevnik (red „powershell“) [logika-status] isto kao #153 |
| 209 | Spolja | app/winsetup.py:527 subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & "{exe[- | app/winsetup.py:527 | NE MOŽE Windows deinstaler | Mirko: instalirana kopija → Settings → Uninstall → PDFactory nestane iz Aplikacija i sa diska → ako ne, pošalji snimak (vezano za L2: app se pre toga ne gasi) [logika-status] |
| 210 | Spolja | app/winsetup.py:655 subprocess.Popen(["explorer", "/select,", str(Path(path))], | app/winsetup.py:655 | NE MOŽE Windows Explorer | Mirko: otvori PDF → meni pored imena fajla → „Show in folder“ → Explorer se otvori sa označenim fajlom → ako ne, pošalji snimak ekrana i data\logs\pdfactory_<datum>.log [logika-status] isto kao #95 |
| 211 | Spolja | install.pyw:64 p = subprocess.Popen([str(c) for c in cmd], cwd=APP, stdout= | install.pyw:64 | NE MOŽE install.pyw | Mirko: zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status] isto kao #156 |
| 212 | Spolja | install.pyw:140 subprocess.Popen([str(PYW), str(APP / "PDFactory.pyw"), "--i | install.pyw:140 | NE MOŽE install.pyw | Mirko: zip kopija → dvoklik „Install PDFactory.vbs“ → prozor sa napretkom, data\install.log raste → ako ne, pošalji install.log [logika-status] isto kao #156 (posle instalacije se otvori PDFactory) |
| 213 | Spolja | GitHub release: ispravan | dopisano | OK | [logika-status] behind 1, verzija 0.7.0 |
| 214 | Spolja | GitHub release: drugi ispravan oblik (tag bez v, .EXE, više asset-a, prazno ime) | dopisano | OK | [logika-status] behind 1 |
| 215 | Spolja | GitHub release: ista / starija verzija | dopisano | OK | [logika-status] behind 0 |
| 216 | Spolja | GitHub release: bez asset-a | dopisano | OK | [logika-status] behind 0 |
| 217 | Spolja | GitHub release: assets null / asset bez URL / lista / string | dopisano | NALAZ L6 | [logika-status] 500 |
| 218 | Spolja | GitHub release: pokvaren (višak zareza) / odsečen / prazan | dopisano | OK | [logika-status] ok:false |
| 219 | Spolja | GitHub release: 500 / 403 rate limit | dopisano | OK | [logika-status] ok:false |
| 220 | Spolja | GitHub release: sporo (12 s) | dopisano | OK | [logika-status] timeout 10 s, ok:false |
| 221 | Spolja | GitHub release: tag „latest“ / „0.7.0-beta.1“ | dopisano | OK | [logika-status] behind 0 / 1 (latest API ne vraća prerelease) |
| 222 | Spolja | Preuzimanje: ispravno / 404 / odsečeno sa dužinom / bez dužine | dopisano | OK | [logika-status] samo ispravno se pokreće |
| 223 | Spolja | Preuzimanje: bez size u API + odsečeno | dopisano | OK | [logika-status] 100 B pokrenut — već u QUALITY_REPORT („ažuriranje nije potpisano“) |
| 224 | Spolja | Update dva puta odjednom (server) | dopisano | OK | [logika-status] Setup pokrenut 2×, ali UI isključi dugme (app.js:1520) — napomena |
| 225 | Spolja | git: behind / ponovljen pull / divergirano / bez git-a / pip greška | dopisano | OK | [logika-status] git_upd.py |
