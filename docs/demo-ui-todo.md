# App changes for the demo on Thursday 10 Dec

Order of work: items 1 and 2 on Tue 8 Dec (tag `demo-2` when both work), items 3-5 on Wed 9 Dec.

1. "Kies map…" button (tab 1 · Data). A button that opens the Windows folder picker, so the researcher
   clicks instead of typing a path. Use the PowerShell FolderBrowserDialog that run_f5.ps1 already uses,
   in a short subprocess, with a TopMost owner form so it opens on top of the browser; cancel = nothing
   changes. The chosen path fills the text box, then a short preview (folder name, number of files per
   perspective subfolder), then "Inlezen". Keep the text box as fallback. If the dialog cannot open,
   show "Plak het pad in het vak" instead of an error. Test the subprocess call with a mock.

2. Review feedback (tab 3 · Beoordelen). Make it obvious that a decision is saved: a toast and the
   status badge changing immediately. Show "x van y beoordeeld" per section and for the whole report.
   On 1 Dec review clicks seemed not to be saved before the laptop shut down: check that each decision
   is written to disk at once (not only at the end), and add a test for it.

3. Projects (start screen). A list of projects before the tabs. A project = one work folder under
   %USERPROFILE%\InnoBeweegLab\projecten\<name>\ (INNO_PROJECTS_DIR to change), with a small
   project.json (name, case, created, last opened). Per project: name, neighbourhood, last opened,
   status (no data / data imported / report ready / x of y claims reviewed / exported), button "Verder".
   "Nieuw project" asks a name and opens an empty tab 1. "Bestaande map toevoegen" registers an
   existing work folder in place (e.g. C:\Users\HP\InnoBeweegLab-demo\workspace). Sidebar: current
   project and "Ander project". When a project already has data, tab 1 opens with a status card
   (files parsed/unparsed, import date) and the import form collapsed. The F5 work folder never
   appears. INNO_WORKSPACE still opens one folder directly (scripts and run_f5.ps1 keep working).

4. Report panel (tab 3). Two columns: left the claims with status and decision buttons; right the
   section text as in the report, the selected claim highlighted, and below it the cited evidence and
   its source rows (file, sheet, row/cell) with the cited numbers highlighted. A "Heel rapport" toggle
   shows all sections with each claim's status colour. No custom JavaScript component.

5. Vision in tab 1b as a background job (like the report job, one image at a time, visible time limit),
   so the screen never freezes. Lowest priority; skip if time runs out.

Rules: tests on synthetic fixtures only; all tests pass; commit and push after each item. Never touch
freeze-2, the freeze-2-run checkout or the stage-1 workspace. After each item, stop and describe what
the screen looks like, and remind Alex to restart the app (0 - Stop de app, then the launcher) to see it.
