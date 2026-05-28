# Workbench Maintenance Plan

Date: 2026-05-27

## Goal

Keep the phase-one report workbench fully usable for a single user:

- import a Markdown file
- annotate and configure placeholders directly
- iterate with `dry_run`
- inspect preview, logs, and failures
- generate a final DOCX

At the same time, reduce redundancy without weakening the current backend resource boundaries or the plugin-style filler extension model.

## Constraints

- Keep `templates`, `profiles`, and `runs` as the primary workbench resources.
- Do not remove legacy backend endpoints that still serve compatibility or existing tests.
- Prefer cleanup that lowers coupling and maintenance cost without reopening the entire frontend shell.

## Planned Changes

### 1. Immediate usability fixes

- [x] Make Markdown upload decoding tolerant of:
  - UTF-8
  - UTF-8 with BOM
  - GB18030-compatible Chinese encodings
- [x] Return a clear client error when upload decoding fails.

This directly supports the main “import a Markdown file and start editing” workflow.

### 2. Frontend dead-code cleanup

Remove files that are no longer on the active workbench path:

- [x] `frontend/src/hooks/useReportAgent.js`
- [x] `frontend/src/components/preview/PreviewPanel.jsx`
- [x] `frontend/src/components/sidebar/DocumentOutline.jsx`
- [x] `frontend/src/components/sidebar/PlaceholderNavigator.jsx`
- [x] `frontend/src/components/sidebar/PlaceholderPalette.jsx`
- [x] `frontend/src/components/common/PlaceholderChip.jsx`

These belong to the earlier frontend shell and are not used by the current hybrid workbench.

### 3. Documentation cleanup

Rewrite the repo-facing docs so they match the actual product:

- [x] root `README.md`
- [x] `frontend/README.md`

The updated docs should describe:

- the single-user workbench flow
- the current frontend layout
- the current backend resource APIs
- runtime proxy configuration
- filler/plugin extension points

### 4. Repository hygiene

- [x] expand `.gitignore` for Python caches, test caches, frontend build output, and logs
- [x] stop tracking committed `__pycache__` artifacts that do not belong in source control

## Additional fixes completed

- [x] Fix `WorkbenchStore.delete_template` cursor access after connection close
- [x] Fix `delete_template` path traversal vulnerability
- [x] Extend `TemplateCompiler` authoring syntax to all 6 filler types (llm, rag, calc, table, db, image)
- [x] Unify version numbers to `0.5.0`
- [x] Fix `RAGFiller._post_process` double system prompt
- [x] Optimize Markdown upload decoding (fast path for BOM detection)
- [x] Add `TemplateCompiler` compilation cache (content hash → CompileResult)
- [x] Enable MonacoEditor `largeFileOptimizations`
- [x] Introduce FastAPI dependency injection (`Depends`) for store/workbench/compiler

## Explicit non-goals for this pass

- no backend API surface rewrite
- no full `App.jsx` decomposition rewrite
- no new multi-user, workspace, or platform abstractions
- no removal of `SettingsPanel`, because it still serves as a fallback advanced configuration surface

## Verification

- backend API test coverage for upload decoding and workbench resources
- frontend node tests
- `npm run lint`
- `npm run build`
- spot-check that the main workbench smoke flow still works after cleanup
