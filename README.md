# Canvas ChatGPT Connection

Skillen hjälper dig som studerar på Högskolan Väst att hålla koll på nya anslag, deadlines och återkoppling. Codex kan också hitta kurs-PM och seminarieinstruktioner och spara en kursöversikt med källänkar på din dator. Skillen är fristående från Högskolan Väst.

## Kom igång

> Lägg till skillen `canvas-chatgpt-connection` från github.com/davidadamjeff.

Det här är rätt repo för den uppmaningen. [Skillen och alla filer den behöver](https://github.com/davidadamjeff/canvas-chatgpt-connection/tree/main/.agents/skills/canvas-chatgpt-connection) finns här på GitHub.

Om du börjar i vanliga **Chat**, byt till **Work** i ChatGPT-appen på datorn och öppna en Work-chatt. Välj **Lokal** om appen visar det valet. I Work kan du skriva:

> Hämta https://github.com/davidadamjeff/canvas-chatgpt-connection lokalt, läs skillens SKILL.md och hjälp mig att göra min första Canvas-koll.

Work kan använda lokala filer och verktyg när de är tillgängliga. Om Work saknar den lokala åtkomst som behövs, eller om du vill installera skillen med den verifierade installationsvägen, byt till **Codex** och skriv:

> Installera skillen från https://github.com/davidadamjeff/canvas-chatgpt-connection/tree/main/.agents/skills/canvas-chatgpt-connection och hjälp mig att göra min första Canvas-koll.

Efter installation i Codex kan du använda `$canvas-chatgpt-connection`. [OpenAI om Chat, Work och Codex](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex).

### Första steget är din godkända Canvas-token

Instruktionen för hur du hämtar din Canvas-token finns på **[hv-skill.lovable.app](https://hv-skill.lovable.app)**. Följ den först, så har du en token att klistra in i formuläret nedan.

1. Codex ger dig en länk till ett formulär som körs på din dator. Öppna länken, klistra in token i det maskerade fältet och välj **Fortsätt**. Formuläret stängs när webbläsaren tillåter det och Codex fortsätter i chatten. Om du redan har en lokal `keys.yaml` kan Codex använda den.
2. Codex verifierar kontot och väljer kurserna du vill följa. Om kursvalet behöver förtydligas frågar Codex i chatten. Du behöver inte öppna terminalen.
3. Innan första hämtningen frågar skillen om du vill koppla Google Drive och ta med din basgrupps dokument i samma översikt. För HV:s magisterprogram söker den efter mappen **Basgrupp 3** om du inte anger en annan grupp eller delar en direktlänk. Tackar du nej går den vidare med Canvas.

API-synken använder Python 3.10 eller senare och curl. Codex kör skriptet åt dig. Du kan också använda Canvas i webbläsaren om du vill fortsätta utan API-synk.

Vid första hämtningen kan appen be om åtkomst till din studiemapp för att spara anslutningen och kursinformationen. Den kan också be om åtkomst till din Canvas-adress för att läsa kurserna. Codex förklarar vad den behöver tillgång till.

Efter den första lyckade Canvas-kollen frågar skillen om du vill ha automatisk bevakning varje morgon för nya och ändrade händelser, anslag och deadlines.

## Om du bara vill kolla Canvas i webbläsaren

Du kan göra en Canvas-koll direkt i **Work** med den inbyggda webbläsaren.

> Öppna https://hv.instructure.com/ med @Browser och låt mig logga in själv. Kolla nya kursbesked och deadlines den närmaste veckan. Länka till Canvas-källorna och spara översikten i min lokala mapp Canvas-studiestod.

## Högskolan Väst i webbläsaren

1. Be Codex kolla Canvas. Skillen öppnar [HV Canvas](https://hv.instructure.com/) i Codex inbyggda webbläsare.
2. När Codex lämnar över, logga in med ditt HV-konto och välj **Ge tillbaka kontrollen**. Du behöver inte skriva i chatten. Codex stänger inloggningsfliken den öppnade och hämtar kursinformationen i bakgrunden.

Webbläsaren behåller din inloggning tills Canvas ber om en ny. Codex kan använda den aktiva inloggningen för frågor som ”Vad är nytt i mina kurser och vilka deadlines har jag de närmaste sju dagarna?” Du behöver ingen API-token eller Python för webbläsarläget. Om du redan är inloggad i en annan ansluten webbläsare kan du välja Canvas-fliken med `@`. [OpenAI om webbläsaren](https://learn.chatgpt.com/docs/browser).

För magisterprogrammet i ledarskap känner skillen igen kurskoderna och vet var den ska leta efter bland annat kurs-PM, basgruppsuppgifter och seminarier. Varje students Canvas-konto och kursomgång avgör vilka besked som gäller.

## Dina uppgifter

Skillen skapar en synlig mapp som heter `Canvas-studiestod` direkt i din lokala hemmapp för kursinformation och länkar. Codex frågar efter åtkomst om en kursfil saknas eller om appen behöver skrivåtkomst till mappen. Relevanta kursfiler kan laddas ner när du behöver dem. Du kan också be om en lokal att-göra-lista.

Canvas-innehåll som Codex läser för att svara kan behandlas av ChatGPT i båda lägena. Formuläret sparar din senast inskickade token lokalt i `.study-tools/token-backup.yaml` i studiemappen, så att Codex kan fortsätta om anslutningen avbryts. Den verifierade anslutningen sparas i `installation.json`. Inkorgen hämtas separat när du uttryckligen ber om den. Canvas är källan för officiella besked.

Be Codex uppdatera kursvalet om det ändras. Om din token går ut kan du lämna en ny för samma Canvas-konto på samma sätt.
