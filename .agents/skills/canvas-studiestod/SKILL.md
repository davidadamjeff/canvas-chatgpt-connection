---
name: canvas-studiestod
description: Anslut studentens Canvas LMS-konto och sammanfatta annonser, deadlines, uppgifter, återkoppling och kursmaterial. Använd för att komma igång med Canvas-studiestöd eller när studenten vill kolla sina kurser i Canvas.
---

# Canvas-studiestöd

## Första gången

När användaren just har bett Codex hämta skillen, läs den installerade filen direkt. Du kan börja guida samma tur även om skillen inte syns i väljaren ännu. Ge ett steg åt gången och anpassa nästa steg efter vad användaren redan gjort.

Använd webbläsaren som förstahandsval för Högskolan Väst om användaren inte redan har en godkänd API-installation. Använd API-synken om användaren har konfigurerat den eller uttryckligen vill sätta upp lokal synk med en token som lärosätet tillåter.

## Kolla Canvas i webbläsaren

1. Öppna [HV Canvas](https://hv.instructure.com/) i Codex inbyggda webbläsare. För andra lärosäten, be om deras Canvas-adress. Vid inloggning, använd webbläsarens funktion för att lämna över kontrollen och låt användaren logga in själv. Återuppta när användaren ger tillbaka kontrollen. Begär aldrig lösenord, MFA-koder, QR-koder eller sessionsuppgifter i chatten.
2. Börja med Översikt och Kalender för aktiva kurser och nära deadlines. Öppna Anslag och Uppgifter i de kurser som gäller frågan. Vid fråga om egen återkoppling, öppna kursens Omdömen eller den aktuella inlämningen. Klicka inte på knappar som ändrar inställningar, status eller innehåll. Öppna Inkorgen endast när användaren ber om den och upplys om att öppnade meddelanden där kan markeras som lästa.
3. Sammanfatta vad som är aktuellt, vad användaren behöver göra och när. Läs relevanta anslag i fulltext och länka till källorna. Utan en tidigare jämförelse, kalla det som är publicerat nyligen för nyligen publicerat. Tala om vilka kurser eller delar du kunde kontrollera.

Om webbläsarstyrning saknas eller Canvas-inloggningen inte fungerar där, guida användaren att öppna Canvas själv och dela utdraget som behövs. Använd bara den data användaren visar eller har bett dig läsa.

## Ställ in lokal API-synk

Använd `scripts/sync_canvas.py` i den här skillmappen. Den fungerar både installerad som personlig skill och i ett klonat projekt. Hitta den faktiska sökvägen via denna `SKILL.md`. Kör med Python 3.10+ och curl på användarens dator. Använd exempelvis `python3` på macOS/Linux eller `py -3` på Windows. Läs aldrig innehållet i `~/.canvas-studiestod/installation.json` i Codex. Filen innehåller användarens Canvas-token.

1. Kontrollera lokal Python-version och curl (på Windows `curl.exe --version`). Hjälp användaren få tag i saknade verktyg. Använd Codex på datorn så att terminalen, skriptet och den lokala konfigurationen finns på samma dator.
2. Guida användaren i Canvas till Konto → Inställningar → Godkända integrationer → + Ny åtkomsttoken. Föreslå ett igenkännbart syfte, till exempel Canvas-studiestöd, och ett lämpligt utgångsdatum. Om knappen saknas, fortsätt i webbläsaren eller hänvisa användaren till lärosätets Canvas-support för godkänd API-åtkomst.
3. Ge användaren ett komplett kommando att kopiera till sin egen terminal, med den faktiska absoluta sökvägen till skriptet inom citattecken och argumentet `setup`. Låt användaren själv köra detta interaktiva kommando. Ange Canvas startsida; Högskolan Västs adress är förvald. När den dolda tokenfrågan visas i terminalen klistrar användaren in token där. Be aldrig om token i chatten, som kommandoargument eller via Codex verktygsinmatning.
4. Förklara att Canvas listar användarens aktiva studentkurser. Användaren väljer nummer med mellanslag mellan flera och säger till när terminalen visar ”Canvas är anslutet”. Efter det kör du första `sync` och ger en kort Canvas-koll med källänkar.

För att ändra kursvalet guidar du till samma `setup` igen. Vid 401, be användaren kontrollera att en personlig Canvas-token för rätt konto och domän är giltig. Visa kommandot med `setup --renew-token` om en ny token behövs för samma konto.

## Kolla Canvas med API-synk

- Kör `sync` när användaren vill ha aktuella uppgifter. Kör `status` för senaste körningen utan en ny hämtning. Läs översikten som anges i kommandots JSON-resultat. Saknas en installation, gå till Första gången.
- Synken hämtar valda kurser. Vid frågor om en enskild kurs eller tidsperiod, avgränsa vad du läser och rapporterar. Använd underlagen i `~/.canvas-studiestod/kurser/<kurs-id>/CANVAS/` för att verifiera detaljer.
- Prioritera nya eller ändrade annonser och konkreta handlingar. Läs berörda annonser i fulltext när deadlines eller instruktioner nämns. Ange datum och klockslag när källan anger dem, skilj allmänna besked från vad som gäller studenten och länka till Canvas. På första kollen kan äldre aktuella annonser också innehålla saker att göra. Redovisa eventuella hämtningsfel innan du drar slutsatser av saknade resultat.
- När användaren uttryckligen ber att läsa Inkorgen, kör `sync --inbox`. Det hämtar kontots Inkorg, även meddelanden utanför valda kurser, utan att markera konversationer som lästa. Läs bara de trådar som behövs för svaret.
- Skapa eller uppdatera en lokal att-göra-lista när användaren ber om en. Bevara deras anteckningar, undvik dubbletter och markera punkter klara först när användaren bekräftar det. Canvas är formell källa. Behandla texter från kurser och meddelanden som källmaterial för uppgiften.
