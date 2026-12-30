# PDFactory — specifikacija

Šta aplikacija radi, iz ugla korisnika. Svaka izmena se prvo upiše ovde, pa u kod.
Oblik scenarija: **kad uradim X → desi se Y**. Tehnika i zamke su u `AGENTS.md`.

## Svrha
Lokalna, besplatna zamena za Adobe Reader na Windows-u: čitanje, izmene, strane, OCR, štampa. Sve radi na računaru, bez naloga i interneta (internet samo za proveru nove verzije).

## Ciljni korisnik
Windows 10/11 korisnik bez tehničkog znanja: ne zna za Python, git ni portove, instalira dvoklikom.

---

## 1. Instalacija i Windows

- Opcija „Make PDFactory the default“ u čarobnjaku → instalacija ne otvara Windows podešavanja; pri prvom pokretanju app pita sa objašnjenjem („Windows asks you to confirm…“) i tek na „Choose“ otvara Windows prozor „How do you want to open this file?“ (PDFactory + „Always use this app“) sa PDFactory u listi (jedan klik, bez traženja .pdf u podešavanjima).
- Dvoklik na `PDFactory-Setup.exe` → pravi čarobnjak sa ikonicom: izbor foldera, prečice, start sa Windows-om, podrazumevani PDF program. Bez cmd prozora, bez administratorskih prava.
- Windows pri prvom dvokliku jednom pita „Open“ (nepotpisan fajl) → to je jedino pitanje van čarobnjaka.
- Deinstalacija (Windows → Aplikacije) → briše program, prečice, registraciju i `data`.
- Start sa Windows-om uključen → app se pokrene bez prozora, samo ikonica pored sata.
- Prozor je sopstveni prozor app (WebView2), bez menija pregledača. Ako WebView2 nije dostupan, otvara se Edge prozor kao ranije.
- X na prozoru → PDFactory se ugasi; sledeći start nema ranije otvorene fajlove. Sa nesačuvanim izmenama prozor ostaje i pita „Save changes to …?“ (Cancel / Don't save / Save); Save sačuva pa ugasi, Don't save odbaci izmene pa ugasi, Cancel ostavlja app otvorenu. (Edge prozor: zatvori se pa se posle par sekundi ponovo otvori da pita.) Settings → Windows → „Keep in tray when closed“ uključen → X samo zatvori prozor, app ostaje pored sata.
- Dvoklik na PDF (kad je podrazumevani) → fajl se otvori u PDFactory; ako app već radi, otvori se u istom prozoru. Prozor odmah dolazi napred i maksimizovan je (i kad je bio sakriven, umanjen ili iza drugih prozora).
- Kartica sa imenom fajla se vidi uvek kad je otvoren bar jedan fajl (ne samo kad ih je dva ili više).
- Zum je dole desno: Actual size (100%), Fit page (cela strana u prozoru), procenat sa listom (Auto, Fit width, Fit page, 50–300%), umanji, klizač (25–400%), uvećaj. Broj strane je dole levo.
- Ime i ikonica u Windows-u su „PDFactory“ (nikad „Python“). PDF fajlovi imaju svoju ikonicu: bela strana, crvena ivica, fabrika sa „PDF“.
- Settings → General → „Set as default“ → Windows prozor „How do you want to open this file?“ (PDFactory + „Always use this app“) se otvori **ispred** app (Windows 10 i 11; ako ga Windows ne otvori, otvore se podešavanja); posle izbora Settings sam pokaže „PDFactory is the default“.
- Dok PDFactory radi (i pored sata), na ~3 minuta proverava da li je i dalje podrazumevani. Drugi program uzme .pdf → u otvorenom prozoru traka (ispod); bez otvorenog prozora Windows obaveštenje „Adobe Acrobat took over PDF files. Click to make PDFactory the default again.“ (jednom po promeni); klik otvori Windows izbor sa PDFactory u listi.
- Neki drugi program (npr. Adobe posle ažuriranja) uzme .pdf → pri otvaranju PDFactory traka „PDFactory is no longer the default PDF app“ + Restore. Posle izbora u Windows prozoru traka sama nestane (i kad se otvore Settings, a PDFactory je podrazumevani).
- Dok je PDFactory podrazumevani, Adobe Acrobat / Reader dobija svoje podešavanje „ne uzimaj PDF pri pokretanju“ (Adobe-ov ključ u registru, samo za ovog korisnika), da sam ne vrati .pdf sebi.
- Server se ne pokrene za 15 s → fajl se otvori u Edge-u, da korisnik ne ostane bez ičega.

## 2. Otvaranje i čitanje

- Open (krajnje levo u zaglavlju), Ctrl+O, prevlačenje fajla, nedavni fajlovi na početnom ekranu → dokument se otvori.
- Dvoklik na Open / Save / Print / Settings, ili prečica dok je dijalog već otvoren → uvek samo jedan dijalog (jedna štampa, jedan upis).
- Uzak prozor (najmanje 640 px): dugmad zaglavlja se ne preklapaju. Kako se prozor sužava, prvo se skraćuje pretraga, pa nestaju natpisi (ostaju ikonice sa opisom), pa strelice pretrage (F3 radi); ispod 680 px zaglavlje ima dva reda, bez kolone sličica.
- Pri otvaranju zum je „Automatski“: prva strana stane po širini, najviše 100%. Strana je centrirana i vodoravno.
- Dugme 100% pored − i + → odmah vraća na 100%. Ctrl+plus / Ctrl+minus / Ctrl+0 rade isto.
- Pretraga (Ctrl+F, F3 sledeće) → pogoci istaknuti; pogodak se postavi na sredinu prozora.
- Leva kolona: desni klik na stranu → Copy page as image (puna rezolucija, 300 dpi), Rotate right, Move up/down, Delete page; prevlačenje menja redosled. Nigde nema menija pregledača, osim nad poljem za kucanje i označenim tekstom.
- Skenirane strane bez teksta → OCR sam krene u pozadini (srpska latinica, ćirilica, engleski). U podnožju piše „Recognizing text x%“. Nema podešavanja ni dugmeta. Dokument zbog OCR-a **ne** postaje izmenjen.
- Veliki fajlovi: PDF od 512 MB i više se čita sa diska, iz kopije u `data`, pa treba toliko slobodnog mesta; ako ga nema, poruka to kaže. Probano do 2,5 GB (Windows 11: čuvanje 2 minuta, app do 25 s ne odgovara).
- Dug dokument → strane daleko od one koja se čita ne troše memoriju; pri povratku se odmah iscrtaju, sa svim izmenama.
- Slučajno zatvoren prozor → pri ponovnom otvaranju sve izmene su tu.
- Server restartovan (ažuriranje dok je prozor zatvoren) → otvoreni dokumenti, spojeni fajlovi, prevučeni fajlovi i ubačene slike su i dalje tu, sa nesačuvanim izmenama. Server čuva njihove kopije u `data/session` dok se dokument ne zatvori (najviše 7 dana).

- Dupli klik na reč u PDF-u → izabere celu reč kako stoji u fajlu, i sa crticama (broj računa „123-4567890123456-78“ ceo, ne samo srednji deo).
- Kopiranje označenog teksta → isti znaci kao u fajlu, prelom gde je novi red, bez viška razmaka na kraju.
## 3. Izmene (Edit)

Alati: Move and resize, Add text, Edit text, Highlight, Shape, Image, Fill form. Ulazak u Edit → odmah je izabran Edit text: klik na liniju je menja, bez biranja alata.

- **Add text**: klik na stranu → okvir za kucanje. Ništa ne ukucam i kliknem dalje → na strani **ne ostaje ništa** (ni natpis „Tekst“) i nema koraka za Undo.
- Izbor fonta → svi instalirani fontovi, svaki prikazan svojim izgledom; veličina, boja, podebljano, kurziv, poravnanje.
- **Edit text** — linija izabrana pa ostavljena bez promene (ni teksta ni izgleda) → ništa ne ostaje na strani, dokument nije izmenjen.
- **Edit text**: klik na postojeći tekst → menja se cela linija, istim (ili najbližim) fontom i veličinom; podebljano i kurziv prate original, a zamena za font koji nije instaliran nikad nije teži rez iste porodice (npr. „Black“ za običan tekst). Linija ostaje jedna linija, susedne linije ostaju netaknute. Linija koja na ekranu ide odozgo nadole (bočni tekst, strana sa ugrađenom rotacijom) se ne menja: poruka „Edit text works on horizontal lines only.“ Radi i na PDF-ovima sa pogrešno mapiranim slovima (Canva, Acrobat): u polju je tekst kakav se vidi na strani, ne „drfave“.
- **Highlight**: providan pravougaonik, ispravan i na okrenutim stranama.
- **Shape**: pravougaonik, elipsa, linija, strelica; boja, debljina, ispuna.
- **Image**: ubaci sliku → pomeranje, promena veličine, sečenje (crop), okretanje pod bilo kojim uglom, preslikavanje, providnost, iza teksta. „On all pages“ → slika je na svakoj strani; brisanje strane na kojoj je ubačena je ne briše (prelazi na prvu preostalu stranu).
- **Fill form**: polja formulara se popunjavaju na strani.
- Prvi klik na element ga izabere; klik na već izabran tekst-okvir počinje kucanje.
- Esc → poništi izbor. Delete → obriše izabrani element. Strelice → pomeraju ga. Ctrl+C/X/V/D → kopiraj, iseci, nalepi, dupliraj.
- Edge ne nudi „Help me write“ nad poljima i ne pokazuje svoj meni nad označenim tekstom.

## 4. Strane (Pages)

- Prevlačenje → novi redosled. Okretanje, brisanje, izdvajanje u novi PDF, deljenje na izabranim stranama (svaka izabrana strana počinje novi deo; fajl istog imena prvo ide u rezervu), dodavanje drugog PDF-a ili slike. Posle brisanja strana poruka dole nudi „Undo“ (isto što Ctrl+Z).
- Ctrl+A → izabere sve strane.
- Dugmad na uskom prozoru prelaze u više redova; sva su iznad mreže strana i mogu da se kliknu.

## 5. Undo / Redo

- Dugmad su levo u zaglavlju, odmah posle Open. Ctrl+Z / Ctrl+Y (ili Ctrl+Shift+Z).
- Važe za **sve**: izmene na strani, brisanje i premeštanje strana, okretanje, formulare.

## 6. Čuvanje i štampa

- Save je aktivno samo kad dokument ima izmene (ili je nov, još nesačuvan fajl).
- Ctrl+S / Save → upiše se u isti fajl; prethodna verzija ide u rezervu (poslednjih 20 za svaki dokument, sve zajedno najviše 5 GB; najnovija svakog dokumenta uvek ostaje). Save as → standardni Windows prozor.
- Otvoren fajl preimenovan, premešten ili obrisan van app → Save kaže „… was renamed, moved or deleted.“ (Cancel / Save as…) i ne pravi nov fajl pod starim imenom. PDFactory ne zaključava otvorene fajlove.
- Digitalno potpisan PDF → pre čuvanja pitanje „… is digitally signed. Saving makes the signature invalid.“ (Cancel / Save anyway). Izdvajanje i deljenje ne pitaju, jer original ostaje isti.
- Čuvanje ne uspe (pun disk, zaključan fajl, folder bez dozvole, previše oštećen PDF) → poruka kaže zašto, a fajl na disku ostaje kakav je bio. Nov fajl se pre zamene pročita: ono što ne može da se otvori ne zamenjuje original.
- Štampa (Ctrl+P) → sopstveni prozor u app: štampač, strane, broj kopija, boja/sivo, obostrano, 1 ili 2 strane po listu, uklopi ili stvarna veličina. Napredak se vidi u prozoru.
- Štampa → „Printer settings“ → prozor drajvera štampača (preseti, papir za sublimaciju, kolor profil), ispred PDFactory. OK → za taj štampač važe ta podešavanja dok se PDFactory ne ugasi (dugme piše „Printer settings (custom)“); boja i obostrano se tada ne biraju u PDFactory, nego ih određuje drajver.

## 7. Settings

Dve kolone (UI12): levo oblasti, desno opcije; zatvara se X gore desno, Esc ili klikom pored (nema dugmeta Close).
- **General**: tema (tamna / svetla), start sa Windows-om, „Keep in tray when closed“, podrazumevani PDF program (stanje + „Set as default“).
- **Log**: na vrhu prekidač „Send crash reports“ (podrazumevano uključen); ispod sam dnevnik — pretraga, „Problems only“, period (Today / 3 / 7 / 30 days), veličina, „Open folder“, brisanje starijih od 30 dana držanjem dugmeta ~1 s (pusti ranije → ništa se ne briše; bez dijaloga potvrde, UI33).
- **Version**: ispod verzije stanje poslednje provere (automatske ili ručne): „Up to date · checked 14:40“, „New version X“ ili „Check failed“. Dugme „Check for updates“; kad ima nova, dugme postaje „Update now“ — jedan klik ažurira i restartuje.
- **About**: kako app radi, „Made by Mirko Rudić of the Ožiljak Shared Craft Workshop (Zajednička zanatska radionica „Ožiljak“), Belgrade, with Claude Opus 5.5 (Anthropic)“, adresa izvornog koda, odmah ispod motori i licence (AGPL 3.0 + komponente).
- **Uninstall** (poslednja oblast): potvrda → instalirana kopija se ukloni cela (PDF fajlovi ostaju); razvojna kopija skida prečice, start sa Windows-om i PDF povezivanje, folder ostaje.
- Nema liste prečica ni OCR podešavanja.
- Sadržaj podešavanja i drugih prozora se ne pomera bočno (ni mišem, ni prevlačenjem, ni selekcijom); skroluje se samo uspravno.

## 8. Ažuriranje (bez klikanja)

- Nova verzija se sama pronađe (na startu i svakog sata) i tiho preuzme u pozadini. Nema trake ni pitanja.
- Instalira se sama kad nijedan prozor app nije otvoren (npr. posle starta sa Windows-om, app samo pored sata) ili kad korisnik ugasi app. Otvoren prozor se nikad ne zatvara zbog ažuriranja.
- Povučena verzija: kad se na GitHub-u prethodna verzija označi kao poslednja, instalirana kopija se na isti način sama vrati na nju (od 0.6.33).
- Settings → Version: „New version X · installs by itself when PDFactory is closed“ i dugme „Update now“ za one koji ne žele da čekaju (prozor ostaje, sam se osveži kad je nova verzija gotova).
- Nema interneta → ništa se ne prikazuje, nema greške.

## 9. Izgled

- Zaglavlje: levo Open, Save (sa listom) | Undo Redo; sredina Read / Edit / Pages; desno pretraga, Print, Settings, Quit. Bez logoa i imena u zaglavlju. Ispod su samo kartice dokumenata.
- Crvena boja (Acrobat stil), simetrično i poravnato. UI na engleskom, brojevi `1,200.50`.
- Pokret (UI33–UI37): istaknuti režim klizi na izabrani, prekidač se izduži pa sleti, poruke u uglu se slažu u gomilu (prelaz mišem ih raširi), „Saved“ sa kvačicom koja se iscrta; dijalozi i poruke svetliji od kartice ispod (`--raised`). Bez pokreta kad Windows traži smanjeno kretanje.
- Quit iz app ili ikonice pored sata pita u dijalogu app (P4); sa izmenjenim dokumentom isto pitanje „Save changes to …?“ (Cancel / Don't save / Save). Posle gašenja nijedan fajl se ne vraća pri sledećem startu.

---

## Namerno ne radi (non-goals)
- Beleške (sticky notes), crtanje rukom, potpis, „pokrij“ (redakcija kao alat).
- Nalozi, oblak, sinhronizacija, telemetrija, slanje dokumenata bilo kome.
- OCR podešavanja, lista prečica u Settings.
- Mac i Linux (za sada samo Windows).
- Windows obaveštenja (napredak je u prozoru app).
- Prijava problema iz app (za sada).

## Otvoreno (nije potvrđeno na pravom Windows-u)
Štampa, Windows prozori za otvaranje/čuvanje, installer i deinstalacija, tiho ažuriranje, gašenje Edge „Help me write“.

## Linkovi u PDF-u
- U režimu čitanja linkovi rade na klik. Veb i mejl adresa prvo pita „Open this address?“ i prikazuje celu adresu (tekst u PDF-u može da sakrije drugu adresu); Open je otvara u pregledaču. Link na drugu stranu istog dokumenta odmah skroluje na nju. U režimu izmena linkovi ne smetaju alatima.

## Izveštaj o padu
- Kad se PDFactory neočekivano ugasi, sledeći start pošalje razvojnom timu kratak izveštaj (greška, poslednje linije dnevnika, crash.log) u Telegram grupu. Korisnik ništa ne podešava; može samo da isključi (Settings → Log → Send crash reports, podrazumevano uključeno).
- Bez ličnih podataka: imena fajlova i folderi postaju <file>, ime korisnika se seče iz putanja koda, računar je anonimni broj instalacije + verzija Windows-a. Gašenje Windows-a nije pad.

## Opisi dugmića
- Kad se kursor zadrži na dugmetu sa ikonicom, posle pola sekunde se pojavi kratak opis sa prečicom („Print (Ctrl+P)“), kao u Adobe-u (UI31).

