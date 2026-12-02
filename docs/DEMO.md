# Visit to InnoBeweegLab, 3 December 2026: demo and F5

Two laptops, nothing installed during the visit:

- **Alex's laptop** (i7-1165G7, 16 GB, CPU only): the demo. Oss is imported in
  `C:\Users\HP\InnoBeweegLab-demo\workspace`; a full E2 report was made in advance (1 Dec: 8 sections,
  0 failed, 67.5 min, U 6.8%, peak 8.3 GiB); one infographic was read in advance by the vision model.
- **The InnoBeweegLab laptop** (HP ProBook, Core 5 120U, 16 GB): F5. The product owner installed the
  package beforehand (`INSTALLATIE.md`). F5 = one complete report of the stage-1 winner (E2, seed 42,
  CPU only) from the frozen code (freeze-2, 44def27), about 1.5 to 2 hours. It never uses the vision model.

Nothing leaves either laptop; no hosted model is used. The package holds no research data: the
InnoBeweegLab laptop uses their own copy of the Oss folder.

**Bring:** Alex's laptop and charger, this page. **First:** the written agreement that the data stays on
the laptop and is pseudonymised.

## 1. Start F5 first, on the InnoBeweegLab laptop (5 minutes, with their OK)

1. Laptop on the charger. Close the browser, Teams and Outlook (F5 needs 9 GB free memory).
2. Double-click **Start F5-meting**. The first time, a folder picker asks for their Oss folder: F5 imports
   it with the frozen code into its own work folder (`InnoBeweegLab\f5-workspace\`).
3. The window shows the checks (code 44def27, clean, on mains, free memory, "images: 13 images, 54 map
   measurements, no model readings") and then "start". Leave the window and the lid open; it may be
   minimised. Do not use that laptop for anything heavy until it ends with **F5: PASS** or **NOT MET**.

## 2. The demo on Alex's laptop (about 45 minutes)

Before the visit: close the Claude app, the browser and Steam. Double-click
`C:\Users\HP\InnoBeweegLab-demo\open_demo_app.bat`. The browser opens http://127.0.0.1:8501 (this laptop
only). Fill in your name on the left: every action is logged on that name.

| Min | Tab | What to do and show |
|---|---|---|
| 0-5 | 1 · Data | The Oss import: files per perspective, duplicates skipped, counts checked against the totals row, the original report kept out of the inputs, the maps measured. If questions without a theme are listed, show how a theme is proposed (on your name, in the audit log). |
| 5-10 | 1b · Afbeeldingen | Left: tick **Expertmodus**. Show the map measurements. Then double-click `open_vision_copy.bat` (a copy of the work folder with the readings made on 2 Dec): the **infographic read in advance** and the symbol-map description. Compare one reading with the image above it and click **Klopt** (or correct it). Unconfirmed readings stay flagged in every claim that uses them. Back with `open_demo_app.bat` before tab 2. Do not review or export in the copy: adding readings renumbered 20 evidence ids, 19 of them cited by the 1 Dec report. No live vision run: on this CPU an infographic took 6.5 to 22 min at 896 px, one timed out (`docs/experiments/vision-feasibility.md`). |
| 10-12 | 2 · Concept maken | Volledig rapport > **Sjabloon zonder taalmodel** > Start. Ready in seconds: the fallback without a model. |
| 12-25 | 3 · Beoordelen | Startpunt: pick the **E2 report made in advance** > **Gebruik dit rapport**. Pick a theme. Badges: green grounded, orange weak, red unsupported. Open a claim: its evidence ids lead to the source file and cell. Approve one, edit one, delete one; a red one needs the confirm box. Show "Audit-log: intact". |
| 25-30 | 4 · Exporteren | Export is blocked while claims are open. Choose the sections you reviewed and export: Word plus the evidence map. The traceability check below the button says "Alle N beweringen herleidbaar" or lists the problems. Open the Word file. |
| 30-45 | 2 · Concept maken | **Eén onderdeel** > a theme > **Per perspectief + synthese** > Concept genereren. The local model writes one section live (4 to 12 min on 1 Dec). Meanwhile: questions. Then review it in tab 3. |

## 3. After F5 has finished (on the InnoBeweegLab laptop)

1. The window ends with **F5: PASS** or **NOT MET** (pass = no failed sections, peak model memory at most
   9.6 GiB). Take a photo of the last lines.
2. Double-click **Wijkscan-tool**, go to **3 · Beoordelen > Startpunt**, pick the report marked
   **F5-meting** and review a few claims like any other.
3. Alex collects only `f5-workspace\runs\*.json` and the `f5-*.log` (numbers and ids, no text).

## 4. What if

| Problem | What to do |
|---|---|
| F5 says "free memory below 9 GB" | It lists the largest programs. Close them (browser, Teams, Outlook, OneDrive) and start F5 again. Still too little: restart the laptop and start only F5. |
| F5 says "on battery" | Plug in the charger and start again. |
| F5 says "images differ from stage 1" | Do not run it. Photo of the window, send it to Alex: the inputs would not match stage 1. |
| F5 stopped (window closed, laptop slept or shut down) | Start it again with the icon. It is a new run; log the stop as an infrastructure fault. No time for a full run: `run_f5.ps1 -Partial` (two themes) from a PowerShell window in `InnoBeweegLab\`. |
| The demo report in the app was interrupted | Tab 2 shows "onderbroken" and a **Hervatten** (resume) button: it skips the finished sections (it worked on 1 Dec). |
| The browser does not open | Open http://127.0.0.1:8501 by hand. Still nothing: run `stop_app.bat`, then start again. |
| The live section is slow or fails | Show the report made in advance, or the template. Say why: CPU only, a 7B model, 4 to 12 minutes per section. |
| Someone asks for vision live | Not in this version: too slow on CPU (6.5 min per infographic at 896 px; no answer within 10 min at full size). |

**Stop the tool:** `stop_app.bat`. It leaves a running report or F5 alone.
