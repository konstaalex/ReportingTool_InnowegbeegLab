@echo off
rem Stage 2 and 3 runner (deviation log 7 Dec 2026). Double-click, or start detached from a shell.
rem Resumable: start it again on the next night; it skips the runs already done.
set PYTHONUTF8=1
cd /d C:\Users\HP\Desktop\ReportingTool_InnowegbeegLab\.claude\worktrees\freeze-2-run
"C:\Users\HP\Desktop\ReportingTool_InnowegbeegLab\.venv\Scripts\python.exe" -u "%~dp0stage23_run.py" >> "C:\Users\HP\Desktop\ReportingTool_InnowegbeegLab\workspace\stage23-runner.log" 2>> "C:\Users\HP\Desktop\ReportingTool_InnowegbeegLab\workspace\stage23-runner.err"
