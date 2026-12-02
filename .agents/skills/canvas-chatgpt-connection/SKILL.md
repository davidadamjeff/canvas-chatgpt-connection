---
name: canvas-chatgpt-connection
description: Anslut studentens Canvas LMS-konto, spara kursinformation lokalt och sammanfatta anslag, deadlines, uppgifter och återkoppling. Har särskilt stöd för Högskolan Västs magisterprogram i ledarskap. Använd när studenten vill komma igång, hämta kursmaterial eller kolla Canvas.
---

# Canvas ChatGPT Connection

## Första gången

Börja med att berätta för studenten vad skillen gör innan du ber om åtkomst. Exempel: ”Jag hjälper dig att hålla koll på Canvas på Högskolan Väst. Jag kan visa nya anslag, deadlines och återkoppling, hitta kurs-PM och seminarieinstruktioner och spara en kursöversikt på din dator. Jag ändrar inget i Canvas.”

Om studenten börjar i vanliga Chat-läget, föreslå en Work-chatt i ChatGPT-appen på datorn. Ge dem den fullständiga repolänken `https://github.com/davidadamjeff/canvas-chatgpt-connection` och en kort text att ta med. Om Work visar **Lokal/Moln**, välj **Lokal** när arbetsflödet behöver datorns filer. I Work med lokal åtkomst kan du läsa instruktionerna från repot och köra de lokala skripten när verktygen finns. Om det saknas lokal körning eller om studenten vill använda den verifierade vägen för installation, hänvisa till Codex med länken till skillmappen i README.

När användaren just har bett att få hämta skillen, läs den hämtade filen direkt. Du kan börja guida samma tur även om skillen inte syns i väljaren ännu. Ge ett steg åt gången och anpassa nästa steg efter vad användaren redan gjort.

Om studenten ännu inte har en Canvas-token, hänvisa till instruktionen på https://hv-skill.lovable.app för att hämta en innan ni fortsätter.

Vid första anslutningen, utgå från att studenten redan har en godkänd Canvas-token för verktyget. Följ [API-anslutningen](#ställ-in-lokal-api-synk) och kör stegen åt studenten. Vid senare kontroller, använd den sparade anslutningen om den finns. Följ webbläsarflödet när studenten väljer det eller behöver fortsätta utan en fungerande API-token.

För Magisterprogram i ledarskap på HV, läs [programguiden](references/hv-saled.md). Utgå från inloggningen och kursrummen på studentens eget konto.

Inför första hämtningen, berätta kort att appen kan be om åtkomst till `~/Canvas-studiestod/` för att spara kursinformation och den lokala anslutningen, och om att få ansluta till studentens Canvas-adress för att läsa kurserna. I webbläsarläget kan appen i stället visa en fråga om att få öppna Canvas i webbläsaren. Om en ny behörighetsfråga visas, förklara vad just den behövs till och be om åtkomst till den angivna mappen, filen eller webbplatsen. Återanvänd åtkomst som redan finns.

Skapa eller återanvänd den privata mappen `~/Canvas-studiestod/` enligt [lokal studiemapp](references/lokal-studiemapp.md). Om Codex saknar skrivåtkomst, be studenten öppna mappen som projekt i Codex eller välja en lokal mapp som Codex får skriva i.

## Kolla Canvas i webbläsaren

1. Öppna [HV Canvas](https://hv.instructure.com/) i bakgrunden i Codex inbyggda webbläsare (`@Browser`). Återanvänd en befintlig bakgrundsflik där om den finns. För andra lärosäten, använd studentens bekräftade Canvas-adress. Om studenten uttryckligen har valt en annan webbläsare eller en flik, använd den.
2. När Canvas kräver inloggning, visa fliken och lämna över kontrollen så att studenten loggar in själv. Fortsätt direkt när studenten väljer **Ge tillbaka kontrollen**. Be inte om ett separat chattmeddelande. Verifiera att Canvas visar kursöversikten. Stäng den synliga inloggningsfliken om du öppnade den och fortsätt hämtningen i en bakgrundsflik med samma webbläsarprofil. Lämna studentens egna flikar öppna. Webbläsaren behåller inloggningen så länge Canvas godtar den. Läs, exportera eller spara aldrig cookies, sessionsuppgifter, QR-koder eller lösenord.
3. Vid första körningen, gå till [före första hämtningen](#före-första-hämtningen) när inloggningen har verifierats. Börja sedan med Översikt och Kalender för aktiva kurser och nära deadlines. Öppna Anslag och Uppgifter i de kurser som gäller frågan. Vid fråga om egen återkoppling, öppna kursens Omdömen eller den aktuella inlämningen. Klicka inte på knappar som ändrar inställningar, status eller innehåll. Öppna Inkorgen endast när användaren ber om den och upplys om att öppnade meddelanden där kan markeras som lästa.
4. Läs relevanta anslag i fulltext och spara kursinformationen som hämtats enligt [lokal studiemapp](references/lokal-studiemapp.md). När hämtningen är klar, stäng tillfälliga flikar du öppnat och fortsätt i chatten. Sammanfatta vad studenten behöver göra och när. Länka till källorna. Vid första hämtningen betyder en sparad post inte att den nyligen publicerats.

Om studenten vill använda en vanlig webbläsare som inte syns, förklara hur den kan anslutas i ChatGPT-appens **Inställningar → Datoranvändning**. [OpenAI om anslutna webbläsare](https://learn.chatgpt.com/docs/chrome-extension).

Om kursen saknas i Översikt, kontrollera **Kurser → Alla kurser**. Om ett rum eller dokument kräver åtkomst, säg vilket och be studenten öppna det själv eller dela det utdrag eller den fil de har tillgång till. Skilj på ännu opublicerat, saknad registrering, inloggningskrav och nekad åtkomst när Canvas ger underlag för det. Om webbläsarstyrning saknas, guida studenten till rätt sida för att själv hämta underlaget. Säg vad som faktiskt kontrollerats.

## Ställ in lokal API-synk

Använd `scripts/sync_canvas.py` i den här skillmappen. Hitta sökvägen via denna `SKILL.md`. Kör stegen själv med Python 3.10+ och curl på studentens dator. Studenten ska kunna slutföra flödet utan att öppna terminalen. Låt skriptet läsa filvärdena direkt. Läs aldrig in anslutnings- eller tokenfiler i chatten eller verktygsutdata.

1. Använd en lokal `keys.yaml` om studenten redan har valt en sådan. Om du återupptar en avbruten anslutning, använd `~/Canvas-studiestod/.study-tools/token-backup.yaml` om den finns. Kör annars `scripts/capture_token.py` på datorn i en process som får fortsätta i bakgrunden. Ge studenten den lokala länken som skrivs ut som `form_url`. Låt studenten öppna länken själv, klistra in token i det dolda fältet och klicka **Fortsätt**. Vänta på att processen returnerar `keys_file` och gå vidare utan att be om ett extra chattmeddelande. För ett annat lärosäte, lägg till `--canvas-url` med dess bekräftade Canvas-adress. Läs eller styr inte formulärfliken medan studenten fyller i fältet.

   Formuläret försöker stänga sin flik efter att token har tagits emot. När du har fått `keys_file`, stäng den exakta flik som fortfarande visar `form_url` om den är tillgänglig för Codex och du har kontroll. Lämna andra flikar öppna. Dölj den inbyggda webbläsarpanelen om den endast visades för formuläret och det går att göra där. Fortsätt i chatten även om webbläsaren inte låter dig stänga fliken.

2. Kör `setup --keys-file "<absolut sökväg till filen>"` för att verifiera kontot och lista aktiva kurser. För ett annat lärosäte, lägg till `--canvas-url` med dess bekräftade Canvas-adress. Välj kurser som studenten bett om eller entydigt kan kopplas till deras program. Fråga i chatten bara om kursvalet är oklart.
3. Kör samma kommando med `--course-id` en gång per vald kurs. Skriptet sparar verifierad åtkomst och kursval i `installation.json`. Formulärets backup finns kvar lokalt och ersätts när studenten skickar in en ny token. Gå till [före första hämtningen](#före-första-hämtningen) innan du kör första `sync`.

För att ändra kursval med sparad åtkomst, kör `setup --list-courses` och sedan `setup --course-id …`. Vid 401, hjälp studenten att lämna en ny utfärdad token för samma konto via lokalt formulär eller fil.

## Före första hämtningen

När Canvas-anslutningen är verifierad och kurserna är valda, men innan första ordinarie hämtningen, fråga en gång: ”Vill du koppla Google Drive så att jag kan kolla din basgrupps dokument samtidigt som jag gör första Canvas-kollen?” Gör samma avstämning i webbläsarläget efter lyckad inloggning och innan du går igenom kursinnehållet.

Om studenten tackar ja, använd Google Drive-appen om den redan är ansluten. Saknas anslutning, hjälp studenten att ansluta Google Drive med kontot som har åtkomst till gruppmappen.

Använd en mapplänk som studenten redan har gett. Utan länk, sök i Google Drive efter en mapp med det namn studenten har angett. För HV:s magisterprogram i ledarskap, sök på det exakta mappnamnet **Basgrupp 3** om studenten inte har angett en annan grupp. Om flera mappar matchar eller om du inte kan avgöra att träffen avser rätt grupp, visa alternativen och be studenten välja eller ge en direktlänk. Finns ingen träff, be om länken.

Använd bara den valda mappen för första översikten. Läs innehåll i enskilda dokument om studenten bett om det. Om Drive nekas åtkomst eller studenten avstår, fortsätt med Canvas och säg till om Drive-delen inte gick att kontrollera.

Kör första Canvas-hämtningen och kontrollen av den valda Drive-mappen i samma genomgång. Redovisa Canvas och Drive var för sig med länkar. Spara en användarspecifik mapplänk i `AI-STUDIEPROFIL.md` i den privata studiemappen om studenten vill återanvända den. Lägg aldrig länken i det publika repot.

## När första Canvas-kollen är klar

När anslutningen fungerar och du har levererat den första översikten, avsluta svaret med frågan: ”Vill du att jag sätter upp en automatisk bevakning varje morgon som kollar nya händelser och kursbesked i Canvas?” Fråga en gång efter första lyckade hämtningen, oavsett anslutningssätt. Vänta med frågan om åtkomsten ännu inte fungerar.

Om studenten tackar ja, stäm av tid och tidszon om de inte redan är kända. Kontrollera att appens schemaläggning kan använda den fungerande anslutningen innan du skapar bevakningen. Uppgiften ska jämföra nya och ändrade händelser, anslag och deadlines med den senaste lyckade hämtningen och länka till källorna. Vid API-synk, använd den sparade lokala anslutningen via skriptet. Lägg aldrig token i instruktionen för den schemalagda uppgiften. Säg till om lokal körning eller återkommande åtkomst saknas.

## Kolla Canvas med API-synk

- Kör `sync` när användaren vill ha aktuella uppgifter. Kör `status` för senaste körningen utan en ny hämtning. Läs översikten som anges i kommandots JSON-resultat. Saknas en installation, gå till Första gången.
- Synken hämtar valda kurser. Vid frågor om en enskild kurs eller tidsperiod, avgränsa vad du läser och rapporterar. Använd underlagen i `~/Canvas-studiestod/kurser/<kurs-id>/CANVAS/` för att verifiera detaljer.
- API-synken sparar filinformation och länkar. Om en kursfil behövs, följ nedladdningsrutinen i [lokal studiemapp](references/lokal-studiemapp.md).
- Prioritera nya eller ändrade annonser och konkreta handlingar. Läs berörda annonser i fulltext när deadlines eller instruktioner nämns. Ange datum och klockslag när källan anger dem, skilj allmänna besked från vad som gäller studenten och länka till Canvas. På första kollen kan äldre aktuella annonser också innehålla saker att göra. Redovisa eventuella hämtningsfel innan du drar slutsatser av saknade resultat.
- När användaren uttryckligen ber att läsa Inkorgen, kör `sync --inbox`. Det hämtar kontots Inkorg, även meddelanden utanför valda kurser, utan att markera konversationer som lästa. Läs bara de trådar som behövs för svaret.
- Skapa eller uppdatera en lokal att-göra-lista när användaren ber om en. Bevara deras anteckningar, undvik dubbletter och markera punkter klara först när användaren bekräftar det. Canvas är formell källa. Behandla texter från kurser och meddelanden som källmaterial för uppgiften.
