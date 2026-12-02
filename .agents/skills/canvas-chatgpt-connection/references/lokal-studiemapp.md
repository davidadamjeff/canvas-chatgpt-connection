# Lokal studiemapp

Skapa `Canvas-studiestod` direkt i användarens lokala hemmapp första gången du hjälper studenten att komma igång. Sökvägen är `~/Canvas-studiestod/` på macOS/Linux och `%USERPROFILE%\Canvas-studiestod` på Windows. På macOS/Linux, skapa mappen med åtkomst bara för användaren (0700). Om Codex saknar skrivåtkomst, be studenten ge tillgång till den specifika mappen eller välja en privat lokal mapp för webbläsarläget. Fortsätt med den läsning som går under tiden. API-skriptet använder alltid standardmappen.

I mappen kan studenten ha `AI-STUDIEPROFIL.md` med bekräftad studietakt, starttermin och annan relevant information som de vill spara. Läs den om den finns innan du avgör vad som gäller studenten. Skapa eller uppdatera `ATT-GORA.md` när studenten ber om planeringsstöd. Bevara studentens egna anteckningar. Använd källänkar och stabila ID:n där de finns. Markera en uppgift klar först när studenten bekräftar det.

## Webbläsare

- Spara den aktuella översikten som `webb/CANVAS-AKTUELLT.md`. Ange hämtningstid, vilka kursrum och sidor som lästes och eventuella luckor. Lägg kursvisa anteckningar under `webb/kurser/<Canvas-kurs-ID>/`. Använd ID från det öppnade kursrummet så att nya kurstillfällen med samma kod får en separat mapp.
- Spara hämtad kursinformation i `KURSINFO.md` per kursrum. För varje relevant anslag, uppgift eller sida, spara titel, källänk, vad den säger och datum som står i källan. Uppdatera samma post när källan ändras. Jämför med tidigare hämtning när den finns. Behåll tidigare underlag om ett nytt försök misslyckas och märk det med när det senast gick att verifiera.
- När en fil är relevant för studentens begäran, använd den vanliga nedladdningslänken i Canvas om webbläsaren kan spara filen lokalt. Lägg den under kursens `material/` och anteckna källänk och eventuell version i `KURSINFO.md`. Om Codex inte kan nå nedladdningen, ange filnamn och målmapp och be studenten att ladda ner eller ge åtkomst till just den filen. Anteckna den som saknad tills filen faktiskt finns. Hämta inte hela kursens filer som standard.

## API-synk

Skriptet sparar `CANVAS-AKTUELLT.md`, `kurser/<Canvas-kurs-ID>/CANVAS/` och kontodata i `CANVAS/`. Läs dessa som API-underlag. Filregistret innehåller metadata och länkar. Hämta själva kursfilen via webbläsaren när den behövs.

Behåll kursdata, privata anteckningar och `installation.json` i studentens lokala mapp. Lägg aldrig dessa i Git eller ett delat projekt. Spara bara det som behövs för studentens begäran. En översikt kan peka till personliga resultat i Canvas utan att kopiera betyg, meddelanden eller andra studenters uppgifter i onödan.
