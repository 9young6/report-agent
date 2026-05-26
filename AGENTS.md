# Repository Guidelines

## Project Structure & Module Organization
Core backend code lives in `src/report_agent/`. Use `core/` for parsing, export, calculation, and template storage, `fillers/` for pluggable content generators, `clients/` for external service adapters, and `api/server.py` for the FastAPI app. Tests live in `tests/` and generally mirror backend module names, for example `tests/test_generator.py`. Examples and sample data are under `examples/`; prompt templates live in `config/prompts/`; generated reports are usually written to `reports/` or a caller-provided output path. The React editor is isolated in `frontend/src/` with `components/`, `hooks/`, and `utils/`.

## Build, Test, and Development Commands
Install the backend in editable mode with dev tools:
```bash
pip install -e ".[dev]"
```
Run the backend test suite:
```bash
pytest tests/ -v
```
Start the API locally:
```bash
report-agent serve --host 0.0.0.0 --port 8000 --reload
```
Generate a sample report:
```bash
report-agent generate -c examples/config.yaml -t examples/template.md -o report.docx
```
For the frontend:
```bash
cd frontend
npm install
npm run dev
npm run build
npm run lint
```

## Coding Style & Naming Conventions
Follow existing style before introducing new patterns. Python uses 4-space indentation, type hints where practical, `snake_case` for functions/modules, and `PascalCase` for classes such as `ReportGenerator`. Keep filler implementations small and register new types in the established filler registry flow. Frontend code uses ES modules, React function components, `PascalCase` component filenames, and `camelCase` hooks/utilities.

## Testing Guidelines
Backend tests use `pytest`, `pytest-asyncio`, `pytest-cov`, and `respx` for HTTP mocking. Name tests `test_<module>.py` and keep new coverage close to the changed module or command path. Prefer focused unit tests for parsers, fillers, and clients; add integration-style tests when CLI, batch generation, or API behavior changes.

## Commit & Pull Request Guidelines
Recent history follows Conventional Commit style: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`. Keep subjects short and imperative, for example `fix: register fillers during CLI startup`. PRs should describe the user-visible change, note config or API impacts, link related issues, and include screenshots for `frontend/` UI changes.

## Security & Configuration Tips
Do not commit real service keys or internal endpoints. Start from `.env.example`, keep local overrides out of git, and validate output paths through existing backend security helpers when adding new file-writing flows.

## Phase-One Product Direction
Treat phase one as a single-user internal workbench. Keep templates, config profiles, and generation runs as the main backend resource boundaries, and prefer stable backend APIs over frontend packaging work.

## Change Priorities
When making changes, preserve the minimal backend interface first. The frontend should stay lightweight by default and should not grow complex workflow or platform concepts unless the backend capability already exists and truly needs a shell.

## Extension Discipline
Design new models and APIs so future external shells can call the backend directly. Leave extension points at model or API boundaries when useful, but do not pre-build team, workspace, or platform abstractions into the phase-one system.
