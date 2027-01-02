# Runtime boundaries

1. FastAPI applies a request length cap and same-origin check. A signed session cookie identifies the browser. Dataset selection uses a server-side list. Filenames never become server paths.
2. The parser checks file format, dimensions and expanded workbook size. SQLite stores the original bytes. Each synchronous route runs off the event loop. The database transaction ends before expensive computation begins.
3. Each graph invocation owns a copy of its frame. The planner selects fixed tools. Optional provider column hints have a five-second HTTP timeout and deterministic fallback. A disputed calculation can return to the analyst once. Repeating a deterministic operation cannot repair every failure.
4. The report includes its verdict. The server renders the PDF once and stores it with a UUID scoped to the browser. History exposes at most 15 recent runs. Browser reset clears the workspace.

## API

| Method | Route | Contract |
|---|---|---|
| GET | /api/datasets | Known dataset IDs and active selection |
| POST | /api/upload | Multipart file, 5 MiB maximum |
| POST | /api/switch-dataset | Form file_name containing a dataset ID |
| GET | /api/dataset-summary | Preview, dimensions and missing count |
| GET | /api/chart-data | Optional group and metric. Top 12 groups, total across all groups |
| POST | /api/run-agent | JSON query, optional file_name matching the selection |
| GET | /api/history | Session run summaries |
| GET | /api/download-pdf | Optional run_id scoped to this browser |
| POST | /api/reset | Clear current workspace |

Use a cookie-aware client. The server is for a trusted local machine. It lacks multi-user authentication, resource quotas across sessions and distributed job scheduling. The public build contains only sample assets.
