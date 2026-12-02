# Canvas-studiestöd för Codex

Logga in på ditt eget studentkonto i Canvas och fråga Codex vad som är nytt, vilka deadlines du har och om det kommit återkoppling. Du får länkar tillbaka till kursen. Skillen är fristående från Högskolan Väst.

## Kom igång

Öppna Codex-läget i ChatGPT-appen på datorn. Klistra in det här i Codex:

> Hämta och installera skillen från https://github.com/davidadamjeff/canvas-studiestod/tree/main/.agents/skills/canvas-studiestod. Läs dess SKILL.md och guida mig steg för steg tills jag kan göra min första Canvas-koll.

Om Codex ber dig öppna en ny chatt efter installationen, skriv `$canvas-studiestod Hjälp mig att komma igång med Canvas` där. Lokal Codex ingår även med ett gratis ChatGPT-konto, med planens användningsgränser. [OpenAI om Codex på olika planer](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan).

Du kan också klona repot, öppna mappen som projekt i Codex och säga ”Hjälp mig att ansluta Canvas”. Skillen finns redan i projektet.

## Högskolan Väst i webbläsaren

1. Öppna [HV Canvas](https://hv.instructure.com/) i din vanliga webbläsare och logga in. Välj din Canvas-flik med `@` i Codex och be om en Canvas-koll. ChatGPT:s webbläsartillägg stöder Chrome, Edge, Brave, Opera och Vivaldi där funktionen är tillgänglig. [Anslut din webbläsare](https://learn.chatgpt.com/docs/chrome-extension).
2. Du kan också välja `@Browser` för den inbyggda webbläsaren. När Codex lämnar över, logga in i den och ge sedan tillbaka kontrollen.

Webbläsaren behåller din inloggning tills Canvas ber om en ny. Codex kan använda den aktiva inloggningen för frågor som ”Vad är nytt i mina kurser och vilka deadlines har jag de närmaste sju dagarna?” Du behöver ingen API-token eller Python för webbläsarläget. [OpenAI om webbläsaren](https://learn.chatgpt.com/docs/browser).

För magisterprogrammet i ledarskap känner skillen igen kurskoderna och vet var den ska leta efter bland annat kurs-PM, basgruppsuppgifter och seminarier. Varje students Canvas-konto och kursomgång avgör vilka besked som gäller.

## Alternativ med API-token

Om lärosätet har gett dig API-åtkomst genom en godkänd integration för det här verktyget kan du använda lokal synk. Använd webbläsaren i övriga fall. [Canvas om godkänd integration via OAuth](https://developerdocs.instructure.com/services/canvas/oauth2/file.oauth).

Du behöver Python 3.10 eller senare och curl. Codex ger dig kommandot för att installera din utfärdade token i den lokala terminalen med dold inmatning. Välj sedan dina kurser och säg till Codex när det är klart.

## Dina uppgifter

Skillen skapar en synlig mapp som heter `Canvas-studiestod` direkt i din lokala hemmapp för kursinformation och länkar. Codex frågar efter åtkomst om en kursfil saknas eller om appen behöver skrivåtkomst till mappen. Relevanta kursfiler kan laddas ner när du behöver dem. Du kan också be om en lokal att-göra-lista.

Canvas-innehåll som Codex läser för att svara kan behandlas av ChatGPT i båda lägena. Om du använder API-synk lagras även tokenfilen `installation.json` lokalt. Inkorgen hämtas separat när du uttryckligen ber om den. Canvas är källan för officiella besked.

För att byta kurser kör du setup igen. För en utgången token kör du `setup --renew-token` och använder en ny token för samma Canvas-konto.
