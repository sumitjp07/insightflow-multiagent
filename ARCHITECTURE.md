# Architecture

InsightFlow has one user interface, one API and one workflow engine.

## Layers

**UI** - static/index.html with static/theme.css, served by FastAPI at the root path.

**API** - server.py (FastAPI): upload, dataset, analysis and history endpoints.

**Workflow** - workflow/ (LangGraph) coordinates the agents in agents/.

**Tools** - tools/ for file handling, data access, charts and reports.

**Storage** - uploaded files in uploads/, run history in SQLite (memory/).

## Request flow

Browser to FastAPI to LangGraph workflow to agents to tools to report and charts to browser.

Uploads are read as bytes in the API layer and saved through save_uploaded_bytes in
tools/file_tools.py, which validates the file type and strips directory components
from the file name before writing to disk.

## Honest limits

Model output can be wrong. Accuracy and coverage figures shown in the UI come from
the evaluation step of each run; they are not guarantees. Check important results
against the source data before acting on them.
