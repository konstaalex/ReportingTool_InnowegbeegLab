# Installatie van de Wijkscan-tool op de InnoBeweegLab-laptop

Voor: de productowner van InnoBeweegLab. Graag vóór 3 december installeren.
Duur: ongeveer 30 tot 40 minuten in totaal: 5 tot 10 minuten kopiëren en 20 tot 30 minuten installeren.
Het installeren loopt vanzelf; je hoeft er niet bij te blijven.

## Wat je krijgt

- Eén map: **InnoBeweegLab_offline** (ongeveer 6,5 GB; Windows toont 6,43 GB), op een USB-stick of via
  een downloadlink.
- In die map staat alles wat nodig is: Python, Git, Ollama, het taalmodel en de tool zelf.
- Er staan **geen onderzoeksgegevens** in de map. Jullie eigen Oss-map gebruik je pas op 3 december.

## Wat je nodig hebt

- De InnoBeweegLab-laptop (Windows, 16 GB geheugen).
- Minstens **15 GB vrije schijfruimte**.
- De oplader. Sluit de laptop aan voordat je begint.
- Geen internet. De installatie werkt helemaal zonder.

## Stappen

1. **Sluit de laptop aan op de oplader.**
2. **Kopieer de map** `InnoBeweegLab_offline` naar het **Bureaublad**.
   Dit duurt 5 tot 10 minuten.
   Kreeg je een zip-bestand via een downloadlink (`InnoBeweegLab_offline.zip`, ongeveer 7 GB)?
   Klik er dan met de rechtermuisknop op, kies **Alles uitpakken** en kies het Bureaublad.
   Uitpakken duurt ook 5 tot 10 minuten.
   Zie je daarna een map in een map met dezelfde naam? Open dan de binnenste map: daar staat
   `install_offline.ps1`. Dat is in orde.
   Klaar: de map `InnoBeweegLab_offline` staat op het Bureaublad, met daarin onder andere
   `install_offline.ps1` en de mappen `installers`, `model`, `repo` en `wheels`.
3. **Open de map** `InnoBeweegLab_offline` op het Bureaublad.
4. **Klik met de rechtermuisknop** op `install_offline.ps1`.
5. **Kies "Uitvoeren met PowerShell"** (in het Engels: "Run with PowerShell").
   Er opent een blauw of zwart venster met tekst.
6. **Stelt het venster een vraag?**
   - Over "Execution Policy": typ `J` (of `Y`) en druk op Enter.
   - "Security warning ... Run only scripts that you trust": typ `R` (Run once) en druk op Enter.
   - Vraagt het niets? Dan sla je deze stap over.
7. **Vraagt Windows "Wilt u toestaan dat deze app wijzigingen aanbrengt?"** Klik op **Ja**.
   Dit is voor Git, een onderdeel van de tool. Het komt één keer.
8. **Wacht.** Laat het venster open. Je mag het kleiner maken.
   Het venster laat de stappen zien: `== 1.` tot en met `== 10.`
   Stap 1 tot en met 3 (programma's installeren) en stap 8 (tests) duren het langst.
   Er komt geen internet aan te pas.
9. **Klaar ziet er zo uit.** Onderaan staat:
   - `smoke test OK`
   - `== Done in ... min. Installed in C:\Users\...\InnoBeweegLab`
   - Op het Bureaublad staan twee nieuwe pictogrammen: **Wijkscan-tool** en **Start F5-meting**.
10. **Sluit het venster.**

## Controleren of het werkt

1. **Dubbelklik op Wijkscan-tool** op het Bureaublad.
2. Na hooguit een minuut opent de browser het adres **http://127.0.0.1:8501**.
   Dit adres bestaat alleen op deze laptop. Het is geen website.
3. Je ziet het scherm van de Wijkscan-tool met tabbladen.
4. **Afsluiten:** open de map `InnoBeweegLab` in je gebruikersmap (`C:\Users\<jouw naam>\InnoBeweegLab`)
   en dubbelklik op `stop_app.bat`.

**Start de F5-meting nog niet.** Dat doen we samen op 3 december.

## Voorbereiding voor 3 december: de Oss-map

- Zet jullie eigen kopie van de map **Perspectieven Oss** op de laptop, bijvoorbeeld in
  `C:\Users\<jouw naam>\Documents\Perspectieven Oss`.
- Het moet de map zijn met de submappen per perspectief erin.
- Op 3 december vraagt de F5-meting één keer naar deze map. Je kiest hem dan in een venster.
- Stuur deze map of bestanden eruit niet naar Alex. Alleen de map zelf op de laptop is nodig.

## Privacy

- De tool werkt **helemaal offline**. Hij heeft geen internet nodig.
- Het taalmodel draait **op de laptop zelf**. Er gaan geen gegevens naar een online dienst.
- Het scherm van de tool is alleen op deze laptop te zien (adres 127.0.0.1).
- Het herkennen van afbeeldingen met een taalmodel (vision) zit **niet** in deze versie: dat is op een
  laptop zonder grafische kaart nog te traag.

## Als het misgaat

1. **Maak een foto** van het venster met de foutmelding (met je telefoon is prima).
2. **Zoek het installatielogboek.** Het staat in de map `InnoBeweegLab_offline` op het Bureaublad en
   heet `install-` gevolgd door datum en tijd, bijvoorbeeld `install-20261202-1530.log`.
   Er staan geen onderzoeksgegevens in.
3. **Stuur de foto en het logboek naar Alex Constantinescu**, per telefoon of e-mail zoals afgesproken.
4. Je mag de installatie gerust **nog een keer starten** (stap 4 en 5). Wat al klaar is, wordt overgeslagen.

Veelvoorkomende meldingen:

| Melding in het venster | Wat je doet |
|---|---|
| `needs about 15 GB free disk space` | Maak ruimte vrij (bijvoorbeeld de Downloads-map leegmaken) en start opnieuw. |
| `missing in the package` | De map is niet helemaal gekopieerd. Kopieer hem opnieuw en start opnieuw. |
| Git vraagt om toestemming en je klikte "Nee" | Start opnieuw en klik op **Ja**. |
| `FAILED` met iets anders | Foto en logboek naar Alex. |
