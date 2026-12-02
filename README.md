# Canvas-studiestöd för Codex

Logga in på ditt eget studentkonto i Canvas och fråga Codex vad som är nytt, vilka deadlines du har och om det kommit återkoppling. Du får länkar tillbaka till kursen. Skillen är fristående från Högskolan Väst.

## Kom igång

Öppna Codex-läget i ChatGPT-appen på datorn. Klistra in det här i Codex:

> Hämta och installera skillen från https://github.com/davidadamjeff/canvas-studiestod/tree/main/.agents/skills/canvas-studiestod. Läs dess SKILL.md och guida mig steg för steg tills jag kan göra min första Canvas-koll.

Om Codex ber dig öppna en ny chatt efter installationen, skriv `$canvas-studiestod Hjälp mig att komma igång med Canvas` där. Lokal Codex ingår även med ett gratis ChatGPT-konto, med planens användningsgränser. [OpenAI om Codex på olika planer](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan).

Du kan också klona repot, öppna mappen som projekt i Codex och säga ”Hjälp mig att ansluta Canvas”. Skillen finns redan i projektet.

### Första steget är din godkända Canvas-token

1. Codex ger dig ett kommando att köra i din egen terminal. Klistra in den token du redan fått när terminalen ber om den. Inmatningen är dold. Klistra aldrig in token i chatten.
2. Välj dina kurser i terminalen. När Canvas har verifierat ditt konto sparar skriptet token lokalt i `~/Canvas-studiestod/installation.json`. Codex kan sedan använda API-synken utan att fråga efter token igen så länge den är giltig.

API-synken använder Python 3.10 eller senare och curl. Du kan också använda Canvas i webbläsaren om du vill fortsätta utan API-synk.

## Om du börjar i vanliga ChatGPT

Med **Chat** kan du få hjälp att tolka en uppgift eller sammanfatta material du delar. För att öppna Canvas, läsa nya kursbesked och spara en översikt på datorn, välj **Work** i ChatGPT-appen på datorn och öppna en ny Work-chatt. Om appen frågar väljer du **Lokal** för åtkomst till studiemappen. [OpenAI om Chat, Work och Codex](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex).

> Öppna https://hv.instructure.com/ med @Browser och låt mig logga in själv. Kolla nya kursbesked och deadlines den närmaste veckan. Länka till Canvas-källorna och spara översikten i min lokala mapp Canvas-studiestod.

## Högskolan Väst i webbläsaren

1. Be Codex kolla Canvas. Skillen öppnar [HV Canvas](https://hv.instructure.com/) i Codex inbyggda webbläsare.
2. När Codex lämnar över, logga in med ditt HV-konto och välj **Ge tillbaka kontrollen**. Du behöver inte skriva i chatten. Codex stänger inloggningsfliken den öppnade och hämtar kursinformationen i bakgrunden.

Webbläsaren behåller din inloggning tills Canvas ber om en ny. Codex kan använda den aktiva inloggningen för frågor som ”Vad är nytt i mina kurser och vilka deadlines har jag de närmaste sju dagarna?” Du behöver ingen API-token eller Python för webbläsarläget. Om du redan är inloggad i en annan ansluten webbläsare kan du välja Canvas-fliken med `@`. [OpenAI om webbläsaren](https://learn.chatgpt.com/docs/browser).

För magisterprogrammet i ledarskap känner skillen igen kurskoderna och vet var den ska leta efter bland annat kurs-PM, basgruppsuppgifter och seminarier. Varje students Canvas-konto och kursomgång avgör vilka besked som gäller.

## Dina uppgifter

Skillen skapar en synlig mapp som heter `Canvas-studiestod` direkt i din lokala hemmapp för kursinformation och länkar. Codex frågar efter åtkomst om en kursfil saknas eller om appen behöver skrivåtkomst till mappen. Relevanta kursfiler kan laddas ner när du behöver dem. Du kan också be om en lokal att-göra-lista.

Canvas-innehåll som Codex läser för att svara kan behandlas av ChatGPT i båda lägena. Om du använder API-synk lagras även tokenfilen `installation.json` lokalt. Inkorgen hämtas separat när du uttryckligen ber om den. Canvas är källan för officiella besked.

För att byta kurser kör du setup igen. För en utgången token kör du `setup --renew-token` och använder en ny token för samma Canvas-konto.
