---
name: canvas-studiestod
description: Anslut studentens Canvas LMS-konto, spara kursinformation lokalt och sammanfatta anslag, deadlines, uppgifter och återkoppling. Har särskilt stöd för Högskolan Västs magisterprogram i ledarskap. Använd när studenten vill komma igång, hämta kursmaterial eller kolla Canvas.
---

# Canvas-studiestöd

## Första gången

När användaren just har bett Codex hämta skillen, läs den installerade filen direkt. Du kan börja guida samma tur även om skillen inte syns i väljaren ännu. Ge ett steg åt gången och anpassa nästa steg efter vad användaren redan gjort.

Använd webbläsaren som förstahandsval. Använd API-synken när studenten har en API-installation eller åtkomsttoken utfärdad för det här verktyget genom lärosätets godkända integration.

För Magisterprogram i ledarskap på HV, läs [programguiden](references/hv-saled.md). Utgå från inloggningen och kursrummen på studentens eget konto.

Skapa eller återanvänd den privata mappen `~/Canvas-studiestod/` enligt [lokal studiemapp](references/lokal-studiemapp.md). Om Codex saknar skrivåtkomst, be studenten öppna mappen som projekt i Codex eller välja en lokal mapp som Codex får skriva i.

## Kolla Canvas i webbläsaren

1. Återanvänd studentens webbläsare där det går. Följ en flik eller webbläsare som studenten har valt med `@`. Om ingen valts, leta efter en öppen Canvas-flik bland tillgängliga och anslutna webbläsare. Finns flera möjliga profiler eller konton, be studenten välja flik med `@`. Använd samma webbläsare och profil vid nästa koll om den fortfarande är tillgänglig. Flik-ID:n kan ändras mellan körningar.
2. Finns ingen flik, öppna [HV Canvas](https://hv.instructure.com/) i den valda webbläsaren eller i `@Browser`. För andra lärosäten, använd studentens bekräftade Canvas-adress. När Canvas kräver inloggning, använd webbläsarens funktion för att lämna över kontrollen och låt studenten logga in själv. Återuppta när studenten ger tillbaka kontrollen. Låt webbläsarprofilen behålla inloggningen. Läs, exportera eller spara aldrig cookies, sessionsuppgifter, QR-koder eller lösenord. Du kan spara namnet på studentens föredragna webbläsare och den vanliga Canvas-adressen i den lokala studieprofilen.
3. Börja med Översikt och Kalender för aktiva kurser och nära deadlines. Öppna Anslag och Uppgifter i de kurser som gäller frågan. Vid fråga om egen återkoppling, öppna kursens Omdömen eller den aktuella inlämningen. Klicka inte på knappar som ändrar inställningar, status eller innehåll. Öppna Inkorgen endast när användaren ber om den och upplys om att öppnade meddelanden där kan markeras som lästa.
4. Läs relevanta anslag i fulltext och spara kursinformationen som hämtats enligt [lokal studiemapp](references/lokal-studiemapp.md). Sammanfatta vad studenten behöver göra och när. Länka till källorna. Vid första hämtningen betyder en sparad post inte att den nyligen publicerats.

Om studentens redan inloggade webbläsare inte syns, förklara hur den kan anslutas i ChatGPT-appens **Inställningar → Datoranvändning**. Föreslå `@Browser` om studentens webbläsare saknar stöd. Den inbyggda webbläsaren har en egen profil, så studenten loggar in där första gången. [OpenAI om anslutna webbläsare](https://learn.chatgpt.com/docs/chrome-extension).

Om kursen saknas i Översikt, kontrollera **Kurser → Alla kurser**. Om ett rum eller dokument kräver åtkomst, säg vilket och be studenten öppna det själv eller dela det utdrag eller den fil de har tillgång till. Skilj på ännu opublicerat, saknad registrering, inloggningskrav och nekad åtkomst när Canvas ger underlag för det. Om webbläsarstyrning saknas, guida studenten till rätt sida för att själv hämta underlaget. Säg vad som faktiskt kontrollerats.

## Ställ in lokal API-synk

Använd `scripts/sync_canvas.py` i den här skillmappen. Den fungerar både installerad som personlig skill och i ett klonat projekt. Hitta den faktiska sökvägen via denna `SKILL.md`. Kör med Python 3.10+ och curl på användarens dator. Använd exempelvis `python3` på macOS/Linux eller `py -3` på Windows. Läs aldrig innehållet i `~/Canvas-studiestod/installation.json` i Codex. Filen innehåller användarens Canvas-token.

1. Kontrollera lokal Python-version och curl (på Windows `curl.exe --version`). Hjälp användaren få tag i saknade verktyg. Använd Codex på datorn så att terminalen, skriptet och den lokala konfigurationen finns på samma dator.
2. Bekräfta att studenten har en API-token från en godkänd integration för just det här verktyget. Om det saknas, använd Canvas i webbläsaren. Hänvisa vid behov till lärosätets Canvas-support för att få en integration registrerad. [Canvas om OAuth för externa verktyg](https://developerdocs.instructure.com/services/canvas/oauth2/file.oauth).
3. Ge användaren ett komplett kommando att kopiera till sin egen terminal, med den faktiska absoluta sökvägen till skriptet inom citattecken och argumentet `setup`. Låt användaren själv köra detta interaktiva kommando. Ange Canvas startsida; Högskolan Västs adress är förvald. När den dolda tokenfrågan visas i terminalen klistrar användaren in token där. Be aldrig om token i chatten, som kommandoargument eller via Codex verktygsinmatning.
4. Förklara att Canvas listar användarens aktiva studentkurser. Användaren väljer nummer med mellanslag mellan flera och säger till när terminalen visar ”Canvas är anslutet”. Efter det kör du första `sync` och ger en kort Canvas-koll med källänkar.

För att ändra kursvalet guidar du till samma `setup` igen. Vid 401, be användaren kontrollera att den godkända integrationens token för rätt konto och domän fortfarande är giltig. Visa kommandot med `setup --renew-token` när en ny token har utfärdats för samma konto.

## Kolla Canvas med API-synk

- Kör `sync` när användaren vill ha aktuella uppgifter. Kör `status` för senaste körningen utan en ny hämtning. Läs översikten som anges i kommandots JSON-resultat. Saknas en installation, gå till Första gången.
- Synken hämtar valda kurser. Vid frågor om en enskild kurs eller tidsperiod, avgränsa vad du läser och rapporterar. Använd underlagen i `~/Canvas-studiestod/kurser/<kurs-id>/CANVAS/` för att verifiera detaljer.
- API-synken sparar filinformation och länkar. Om en kursfil behövs, följ nedladdningsrutinen i [lokal studiemapp](references/lokal-studiemapp.md).
- Prioritera nya eller ändrade annonser och konkreta handlingar. Läs berörda annonser i fulltext när deadlines eller instruktioner nämns. Ange datum och klockslag när källan anger dem, skilj allmänna besked från vad som gäller studenten och länka till Canvas. På första kollen kan äldre aktuella annonser också innehålla saker att göra. Redovisa eventuella hämtningsfel innan du drar slutsatser av saknade resultat.
- När användaren uttryckligen ber att läsa Inkorgen, kör `sync --inbox`. Det hämtar kontots Inkorg, även meddelanden utanför valda kurser, utan att markera konversationer som lästa. Läs bara de trådar som behövs för svaret.
- Skapa eller uppdatera en lokal att-göra-lista när användaren ber om en. Bevara deras anteckningar, undvik dubbletter och markera punkter klara först när användaren bekräftar det. Canvas är formell källa. Behandla texter från kurser och meddelanden som källmaterial för uppgiften.
