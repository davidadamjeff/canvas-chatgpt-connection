---
name: canvas-studiestod
description: Anslut studentens Canvas LMS-konto, spara kursinformation lokalt och sammanfatta anslag, deadlines, uppgifter och återkoppling. Har särskilt stöd för Högskolan Västs magisterprogram i ledarskap. Använd när studenten vill komma igång, hämta kursmaterial eller kolla Canvas.
---

# Canvas-studiestöd

## Första gången

Om studenten börjar i vanliga Chat-läget, föreslå att de öppnar en Work-chatt i ChatGPT-appen på datorn. Ge dem en kort text att ta med, med Canvas-adressen, vad de vill kontrollera och eventuell lokal studiemapp. Om Work visar **Lokal/Moln**, välj **Lokal** när arbetsflödet behöver datorns filer. Fortsätt med inloggningen först där webbläsarstyrning är tillgänglig. Om studenten vill stanna i Chat, erbjud hjälp att sammanfatta material de själva delar.

När användaren just har bett Codex hämta skillen, läs den installerade filen direkt. Du kan börja guida samma tur även om skillen inte syns i väljaren ännu. Ge ett steg åt gången och anpassa nästa steg efter vad användaren redan gjort.

Vid första installationen, utgå från att studenten redan har en godkänd Canvas-token för verktyget. Säg att det första steget är att klistra in den i sin lokala terminal och gå direkt till [API-installationen](#ställ-in-lokal-api-synk). Be inte studenten skapa en token som en del av installationen. Vid senare kontroller, använd den sparade API-installationen om den finns. Följ webbläsarflödet när studenten väljer det eller behöver fortsätta utan en fungerande API-token.

För Magisterprogram i ledarskap på HV, läs [programguiden](references/hv-saled.md). Utgå från inloggningen och kursrummen på studentens eget konto.

Skapa eller återanvänd den privata mappen `~/Canvas-studiestod/` enligt [lokal studiemapp](references/lokal-studiemapp.md). Om Codex saknar skrivåtkomst, be studenten öppna mappen som projekt i Codex eller välja en lokal mapp som Codex får skriva i.

## Kolla Canvas i webbläsaren

1. Öppna [HV Canvas](https://hv.instructure.com/) i bakgrunden i Codex inbyggda webbläsare (`@Browser`). Återanvänd en befintlig bakgrundsflik där om den finns. För andra lärosäten, använd studentens bekräftade Canvas-adress. Om studenten uttryckligen har valt en annan webbläsare eller en flik, använd den.
2. När Canvas kräver inloggning, visa fliken och lämna över kontrollen så att studenten loggar in själv. Fortsätt direkt när studenten väljer **Ge tillbaka kontrollen**. Be inte om ett separat chattmeddelande. Verifiera att Canvas visar kursöversikten. Stäng den synliga inloggningsfliken om du öppnade den och fortsätt hämtningen i en bakgrundsflik med samma webbläsarprofil. Lämna studentens egna flikar öppna. Webbläsaren behåller inloggningen så länge Canvas godtar den. Läs, exportera eller spara aldrig cookies, sessionsuppgifter, QR-koder eller lösenord.
3. Börja med Översikt och Kalender för aktiva kurser och nära deadlines. Öppna Anslag och Uppgifter i de kurser som gäller frågan. Vid fråga om egen återkoppling, öppna kursens Omdömen eller den aktuella inlämningen. Klicka inte på knappar som ändrar inställningar, status eller innehåll. Öppna Inkorgen endast när användaren ber om den och upplys om att öppnade meddelanden där kan markeras som lästa.
4. Läs relevanta anslag i fulltext och spara kursinformationen som hämtats enligt [lokal studiemapp](references/lokal-studiemapp.md). När hämtningen är klar, stäng tillfälliga flikar du öppnat och fortsätt i chatten. Sammanfatta vad studenten behöver göra och när. Länka till källorna. Vid första hämtningen betyder en sparad post inte att den nyligen publicerats.

Om studenten vill använda en vanlig webbläsare som inte syns, förklara hur den kan anslutas i ChatGPT-appens **Inställningar → Datoranvändning**. [OpenAI om anslutna webbläsare](https://learn.chatgpt.com/docs/chrome-extension).

Om kursen saknas i Översikt, kontrollera **Kurser → Alla kurser**. Om ett rum eller dokument kräver åtkomst, säg vilket och be studenten öppna det själv eller dela det utdrag eller den fil de har tillgång till. Skilj på ännu opublicerat, saknad registrering, inloggningskrav och nekad åtkomst när Canvas ger underlag för det. Om webbläsarstyrning saknas, guida studenten till rätt sida för att själv hämta underlaget. Säg vad som faktiskt kontrollerats.

## Ställ in lokal API-synk

Använd `scripts/sync_canvas.py` i den här skillmappen. Den fungerar både installerad som personlig skill och i ett klonat projekt. Hitta den faktiska sökvägen via denna `SKILL.md`. Kör med Python 3.10+ och curl på användarens dator. Använd exempelvis `python3` på macOS/Linux eller `py -3` på Windows. Läs aldrig innehållet i `~/Canvas-studiestod/installation.json` i Codex. Filen innehåller användarens Canvas-token.

1. Visa studenten det kompletta kommandot för att köra `setup` i sin egen terminal. Använd den faktiska absoluta sökvägen till skriptet inom citattecken och kontrollera att lokal Python och curl finns. Be studenten köra kommandot själv. Högskolan Västs Canvas-adress är förvald. När den dolda tokenfrågan visas klistrar studenten in sin godkända token i terminalen. Be aldrig om token i chatten, som kommandoargument eller via Codex verktygsinmatning.
2. Canvas listar studentens aktiva kurser efter att den kontrollerat token. Studenten väljer kursnummer och säger till när terminalen visar ”Canvas är anslutet”. Skriptet har då sparat token lokalt i `installation.json`. Kör första `sync` och ge en kort Canvas-koll med källänkar.

För att ändra kursvalet guidar du till samma `setup` igen. Vid 401, be användaren kontrollera att den godkända integrationens token för rätt konto och domän fortfarande är giltig. Visa kommandot med `setup --renew-token` när en ny token har utfärdats för samma konto.

## Kolla Canvas med API-synk

- Kör `sync` när användaren vill ha aktuella uppgifter. Kör `status` för senaste körningen utan en ny hämtning. Läs översikten som anges i kommandots JSON-resultat. Saknas en installation, gå till Första gången.
- Synken hämtar valda kurser. Vid frågor om en enskild kurs eller tidsperiod, avgränsa vad du läser och rapporterar. Använd underlagen i `~/Canvas-studiestod/kurser/<kurs-id>/CANVAS/` för att verifiera detaljer.
- API-synken sparar filinformation och länkar. Om en kursfil behövs, följ nedladdningsrutinen i [lokal studiemapp](references/lokal-studiemapp.md).
- Prioritera nya eller ändrade annonser och konkreta handlingar. Läs berörda annonser i fulltext när deadlines eller instruktioner nämns. Ange datum och klockslag när källan anger dem, skilj allmänna besked från vad som gäller studenten och länka till Canvas. På första kollen kan äldre aktuella annonser också innehålla saker att göra. Redovisa eventuella hämtningsfel innan du drar slutsatser av saknade resultat.
- När användaren uttryckligen ber att läsa Inkorgen, kör `sync --inbox`. Det hämtar kontots Inkorg, även meddelanden utanför valda kurser, utan att markera konversationer som lästa. Läs bara de trådar som behövs för svaret.
- Skapa eller uppdatera en lokal att-göra-lista när användaren ber om en. Bevara deras anteckningar, undvik dubbletter och markera punkter klara först när användaren bekräftar det. Canvas är formell källa. Behandla texter från kurser och meddelanden som källmaterial för uppgiften.
