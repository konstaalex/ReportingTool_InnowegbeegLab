# Demo and F5 on the InnoBeweegLab laptop (3 December 2026)

Everything happens on their laptop (HP ProBook, Core 5 120U, 16 GB). Nothing leaves it; no hosted
model is used. The USB stick holds no research data: they use their own copy of the Oss folder.

**Bring:** the USB stick (`InnoBeweegLab_offline\`, about 12.5 GB), Alex's charger as a spare, this page.
**First:** the written agreement that the data stays on this laptop and is pseudonymised.

## 1. Install (about 30 minutes)

1. Laptop on the charger. Copy `InnoBeweegLab_offline\` from the USB stick to the Desktop (about 10 min).
2. Right-click `install_offline.ps1` > **Run with PowerShell**. Windows asks once for admin approval
   for Git: click **Yes**. Question about the vision model: press Enter (**Y**, the default; needs 21 GB free disk).
3. It ends with the test counts of `app` and `f5`, "smoke test OK" and two new desktop icons:
   **Wijkscan-tool** and **Start F5-meting**. Everything is in `%USERPROFILE%\InnoBeweegLab\`.

## 2. The demo (about IMG_TOTAL minutes)

Double-click **Wijkscan-tool**. The browser opens http://127.0.0.1:8501 (this laptop only).
Fill in your name on the left: every action is logged on that name.

| Min | Tab | What to do and show |
|---|---|---|
| 0-5 | 1 · Data | Folder: their Oss folder. Case-id `euterpepark-oss`, name "Euterpepark Oss". **Inlezen**. Show: files per perspective, duplicates skipped, counts checked against the totals row, the original report kept out of the inputs, the maps measured. If questions without a theme are listed, show how a theme is proposed (on your name, in the audit log). |
| IMG_ROW | 1b · Afbeeldingen | Left: tick **Expertmodus**. Vision model **vision_qwen25vl** > **Afbeeldingen analyseren** (IMG_MIN min on this laptop: two infographics, two symbol maps). Meanwhile: questions. Then confirm one reading: compare it with the image above it and click **Klopt** (or correct it). Unconfirmed readings stay flagged in every claim that uses them. The tool unloads the vision model at the end. |
| +2 | 2 · Concept maken | Volledig rapport > **Sjabloon zonder taalmodel** > Start. Ready in seconds. Click **Gebruik dit rapport voor de beoordeling**. |
| +13 | 3 · Beoordelen | Pick a theme. Badges: green grounded, orange weak, red unsupported. Open a claim: its evidence ids lead to the source file and cell. Approve one, edit one, delete one; a red one needs the confirm box. Show "Audit-log: intact". |
| +5 | 4 · Exporteren | Export is blocked while claims are open. Choose the sections you reviewed and export: Word plus the evidence map. The traceability check below the button says "Alle N beweringen herleidbaar" or lists the problems. Open the Word file. |
| +15 | 2 · Concept maken | Eén onderdeel > a theme > **Per perspectief + synthese** > Concept genereren. The local model writes one section live (10-15 min). Meanwhile: questions. Then review it in tab 3. |
| last | – | F5 (section 3). Always last: it needs the laptop for 1.5 to 2 hours. |

The image readings are descriptive: they are not part of F5, which uses the map measurements only (as in
the stage-1 runs). The same step without the browser: `run_images.ps1` in `InnoBeweegLab\` (it logs time
per image, peak memory and flagged readings).

## 3. F5: start it at the end and leave it running (with their OK)

F5 = one complete report of the stage-1 winner (E2, seed 42, CPU-only) from the frozen code
(freeze-2, 44def27). It takes about 1.5 to 2 hours. While it runs, the Wijkscan-tool runs no model
("F5-meting loopt"); the template, review and export keep working.

1. Wait until the live section is done. Close the browser, Teams and Outlook (F5 needs 9 GB free memory).
2. Double-click **Start F5-meting**. The first time, a folder picker asks for the Oss folder: F5 imports
   it with the frozen code into its own work folder (`f5-workspace\`).
3. The window shows the checks (code 44def27, clean, on mains, free memory) and then "start". Leave the
   window and the lid open; it may be minimised. At the end it prints **F5: PASS** or **NOT MET**.
4. Afterwards, the researcher opens the Wijkscan-tool, goes to **3 · Beoordelen > Startpunt**, picks the
   report marked **F5-meting** and reviews it like any other.
5. Later Alex collects only `f5-workspace\runs\*.json` and the `f5-*.log` (numbers and ids, no text).

## 4. What if

| Problem | What to do |
|---|---|
| F5 says "free memory below 9 GB" | It lists the largest programs. Close them (browser, Teams, Outlook, OneDrive) and start F5 again. If it still fails: restart the laptop, start only F5. |
| F5 says "on battery" | Plug in the charger and start again. |
| F5 says "the Wijkscan-tool is making a report" | Wait until tab 2 shows "Rapport klaar", or let that report finish first. |
| F5 stopped (window closed, laptop slept or shut down) | Start it again with the icon. It is a new run; log the stop as an infrastructure fault. If there is no time for a full run: `run_f5.ps1 -Partial` (two themes) from a PowerShell window in `InnoBeweegLab\`. |
| A full report in the app was interrupted (sleep, shutdown) | Tab 2 shows "onderbroken" and a **Hervatten** button: it skips the finished sections. |
| Install fails | The window says which step and where the log is (`install-*.log` next to the script). Run it again: it skips what is done. Git approval refused: run again and click Yes. Under 15 GB free disk: free space first. |
| The browser does not open | Open http://127.0.0.1:8501 by hand. Still nothing: run `InnoBeweegLab\stop_app.bat`, then the icon again. |
| Tab 1b says "schrijfmodel is nog geladen" | Ollama keeps a model 5 minutes after use. Wait, or in PowerShell: `ollama stop qwen2.5:7b`. During F5 image reading is blocked (map measurement still works). |
| The live section is slow or fails | Show a section made earlier, or the template. Say why: CPU only, a 7B model, about 10 minutes per section. |

**Stop the tool:** `InnoBeweegLab\stop_app.bat`. It leaves a running report or F5 alone.
