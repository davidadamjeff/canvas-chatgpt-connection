# Canvas-studiestöd för Codex

Logga in på ditt eget studentkonto i Canvas och fråga Codex vad som är nytt, vilka deadlines du har och om det kommit återkoppling. Du får länkar tillbaka till kursen. Skillen är fristående från Högskolan Väst.

## Kom igång

Öppna Codex-läget i ChatGPT-appen på datorn. Klistra in det här i Codex:

> Hämta och installera skillen från https://github.com/davidadamjeff/canvas-studiestod/tree/main/.agents/skills/canvas-studiestod. Läs dess SKILL.md och guida mig steg för steg tills jag kan göra min första Canvas-koll.

Om Codex ber dig öppna en ny chatt efter installationen, skriv `$canvas-studiestod Hjälp mig att komma igång med Canvas` där. Lokal Codex ingår även med ett gratis ChatGPT-konto, med planens användningsgränser. [OpenAI om Codex på olika planer](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan).

Du kan också klona repot, öppna mappen som projekt i Codex och säga ”Hjälp mig att ansluta Canvas”. Skillen finns redan i projektet.

## Högskolan Väst i webbläsaren

1. Be Codex öppna [HV Canvas](https://hv.instructure.com/) i den inbyggda webbläsaren. Logga själv in när Codex lämnar över webbläsaren.
2. Ge tillbaka kontrollen när du är inne i Canvas. Be till exempel ”Vad är nytt i mina kurser och vilka deadlines har jag de närmaste sju dagarna?”

Det här sättet fungerar med din vanliga Canvas-inloggning och kräver ingen API-token eller Python. Tillgången till webbläsarstyrning beror på din app och dina inställningar. [OpenAI om webbläsaren](https://learn.chatgpt.com/docs/browser).

## Alternativ med API-token

Om ditt lärosäte tillåter en API-token för detta kan du använda lokal synk och jämföra vad som ändrats mellan körningarna. Du behöver Python 3.10 eller senare och curl. Codex hjälper dig att kontrollera det.

1. Logga in i Canvas. Öppna **Konto → Inställningar → Godkända integrationer → + Ny åtkomsttoken**. Menynamnen kan variera. Skapa en token med ett utgångsdatum som passar dig. Om knappen saknas kan ditt lärosäte ha begränsat åtkomsten. [Canvas guide om åtkomsttoken](https://community.instructure.com/en/kb/articles/662901-unknown).
2. Kör kommandot som Codex ger dig i din egen terminal. Klistra in token först när terminalen ber om det med dold inmatning. Håll token utanför chatten.
3. Välj dina kurser i terminalen och säg till Codex när det är klart. Prova sedan ”Vad är nytt i Canvas och vilka deadlines har jag de närmaste sju dagarna?”

## Dina uppgifter

API-skriptet sparar kursdata och token i `.canvas-studiestod` i din hemkatalog. Canvas-innehåll som Codex läser för att svara kan behandlas av ChatGPT i båda lägena. Låt tokenfilen `installation.json` ligga kvar på datorn. Inkorgen hämtas separat när du uttryckligen ber om den. Canvas är källan för officiella besked.

För att byta kurser kör du setup igen. För en utgången token kör du `setup --renew-token` och använder en ny token för samma Canvas-konto.
