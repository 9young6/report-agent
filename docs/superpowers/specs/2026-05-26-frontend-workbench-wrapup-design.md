# Frontend Workbench Wrap-Up Design

Date: 2026-05-26

## Goal

Complete the phase-one frontend wrap-up for the single-user report-generation workbench without turning the UI into a platform shell.

The frontend remains an official thin workbench over the backend. The editor stays central, while the UI is reoriented around the backend resource model:

- `templates`
- `config_profiles`
- `generation_runs`

This work targets the approved scope level `B`:

- keep the editor-centered experience
- connect template management to the new `/templates` resource APIs
- add minimal profile CRUD in the frontend
- route preview and generation through `/runs`
- expose recent run history and run details

This work explicitly does **not** include a full frontend information-architecture rewrite, team/workspace concepts, or a task-center UI.

## Product Shape

The frontend becomes a restrained three-column workbench:

- left column: resource navigation
- center column: editor-first working surface
- right column: template context, profile management, and run inspection

The editor remains the operational center of the screen. The left and right columns provide surrounding context rather than competing primary workspaces.

## Layout

### Left Column

The left column becomes the resource rail. It replaces the current placeholder-oriented navigation as the default primary sidebar.

It contains two lightweight sections:

- template list
- recent run list

The user can switch between these sections without leaving the current draft. The list items stay dense and scan-friendly. No card-heavy dashboard treatment is introduced.

### Center Column

The center column remains the main workspace and keeps:

- the Markdown editor
- the lightweight formatting toolbar
- template import
- template analysis
- save
- preview
- generate

The center column is responsible only for the current draft and the immediate editing flow.

### Right Column

The right column becomes the operational inspector. It contains switchable sections for:

- current template metadata
- placeholder configuration
- profile management and selection
- latest preview/run result summary
- selected run detail

This column must stay compact. It is an inspector, not a second application.

## Interaction Flows

### Template Flow

The template flow is the primary editing loop.

1. The user selects a saved template from the left column or starts a new draft.
2. The center editor loads the template body.
3. The right column shows template metadata, example params, note, and placeholder configuration.
4. Saving uses the new resource API:
   - create with `POST /templates`
   - update with `PUT /templates/{id}`
5. The template list refreshes after save.

The old `/templates/save` endpoint is no longer the primary frontend path. It remains backend-compatible but is not the main workbench flow.

### Profile Flow

Profiles are managed in the right column with minimal CRUD.

Supported phase-one profile categories in the UI:

- `llm`
- `ragflow`
- `output`

`db` profiles may remain supported by the backend but do not need first-class UX unless the existing filler workflows require them during implementation.

The user can:

- create a profile
- edit a profile
- delete a profile
- select one or more profiles for the current run

Sensitive configuration moves out of the old local-only global settings role and into backend profiles. The local UI should not continue to present raw endpoint, key, and output directory fields as the primary operating model for normal workbench use.

### Run Flow

Both preview and generation move to the unified `/runs` flow.

- preview => `POST /runs` with `mode: dry_run`
- generate => `POST /runs` with `mode: generate`

After a run:

- the recent run list refreshes immediately
- the latest rendered preview or latest run summary updates in the right column
- run failures remain visible in history instead of being discarded

Selecting a run from the left column opens its detail in the right column, including:

- status
- mode
- started/finished time
- output path
- error summary
- template snapshot summary
- profile snapshot summary

### Draft Flow

The draft flow stays intentionally strict:

- an unsaved draft may run `dry_run`
- formal DOCX generation requires a saved template resource

This keeps the frontend aligned with the backend resource boundary and prevents formal output from depending on anonymous editor state.

## State Model

The current `App.jsx` state concentration is too broad for the new workbench behavior. State is split into four groups.

### Editor State

Owned by a dedicated draft hook:

- current Markdown source
- current placeholder fillings
- active placeholder
- draft dirty state
- current template binding (`template_id` or unsaved draft)

### Resource State

Owned by a workbench-resource hook:

- template list
- current saved template metadata
- profile list
- selected profile ids for the next run
- recent run list
- selected run detail

### Run State

Owned by a run-actions hook:

- submitting state
- latest preview markdown
- latest run error
- latest successful run summary

### UI State

Owned by the shell:

- active left-column section
- active right-column section
- modal visibility
- delete confirmations
- transient toasts

### Critical Boundary

Draft state and persisted resource state must remain separate.

That means:

- the current editor contents are not the same thing as the saved template record
- viewing a historical run does not overwrite the current draft
- refreshing resource lists does not silently mutate the editor

This separation is required to keep the workbench understandable and to avoid destructive hidden coupling between editing and history inspection.

## Component Plan

The implementation should keep existing editor and placeholder pieces where possible, but recompose the shell around clearer ownership.

### New or Reworked Shell Components

- `WorkbenchShell`
- `ResourceSidebar`
- `TemplateListPanel`
- `RunListPanel`
- `TemplateInspector`
- `ProfileManager`
- `RunInspector`
- `GeneratePanel`

### Existing Components To Retain and Adapt

- `MonacoEditor`
- `Toolbar`
- `ConfigPanel`
- `PreviewPanel`

`SettingsPanel` should be reduced in importance or repurposed. It should not remain the main place where operational backend configuration lives if profiles now represent the supported phase-one configuration model.

## Hook Plan

### `useWorkbenchResources`

Responsibility:

- fetch templates, profiles, and runs
- create/update/delete templates
- create/update/delete profiles
- refresh recent runs
- load run detail

This hook owns backend resource synchronization only.

### `useTemplateDraft`

Responsibility:

- manage the current editable draft
- manage placeholder sync
- track dirty state
- load a saved template into draft state
- create a new draft without forcing an immediate backend write

This hook owns editor-side truth.

### `useRunActions`

Responsibility:

- build `/runs` requests from the current draft + selected profiles
- submit `dry_run`
- submit `generate`
- guard formal generation when the current draft has no saved template id
- refresh run history after completion

This hook owns execution flow.

## API Mapping

The frontend should treat the following as its primary API surface.

### Templates

- `GET /templates`
- `POST /templates`
- `GET /templates/{id}`
- `PUT /templates/{id}`
- `DELETE /templates/{id}`

### Profiles

- `GET /profiles`
- `POST /profiles`
- `GET /profiles/{id}`
- `PUT /profiles/{id}`
- `DELETE /profiles/{id}`

### Runs

- `GET /runs`
- `GET /runs/{id}`
- `POST /runs`

### Template Helpers

- `POST /templates/compile`
- `POST /templates/analyze`

Legacy endpoints may stay available for compatibility, but the workbench should no longer center its main flows around them.

## Error Handling

The UI must expose backend validation clearly and without translation loss.

### Template Errors

- show save errors inline near the template inspector and also in toast form
- do not discard current draft on save failure

### Profile Errors

- show validation failures inline in the profile editor form
- keep unsaved form state so the user can fix and retry

### Run Errors

- display the backend error summary directly in the right-column run summary
- keep failed runs in the recent run list
- preserve the latest successful preview until the user changes context, rather than blanking the main preview area on every failure

### Unsaved Draft Guard

When the user attempts formal generation without a saved template id:

- block the request on the client
- explain that formal generation requires saving the template first
- offer the save action in the same interaction context

## Migration of Existing Frontend Behavior

The current frontend includes:

- local global config state
- legacy template save/load behavior
- placeholder-driven sidebar behavior

The wrap-up changes these semantics as follows:

- local config becomes secondary and should only serve transitional or fallback behavior where needed
- the main sidebar changes from placeholder-first navigation to resource-first navigation
- placeholder editing remains available, but it moves under the right-column inspector rather than being the dominant application structure

The implementation should preserve the existing authoring helpers and placeholder rendering work unless a specific incompatibility requires change.

## Testing Strategy

This work should add focused frontend verification without turning the project into a test-framework migration.

### Automated Frontend Checks

Use a minimal test layer for the new workbench logic, focused on behavior with real request-shape assertions.

Recommended coverage:

- resource hook request/response flow for templates, profiles, and runs
- run-action request construction for `dry_run` and `generate`
- client-side guard that blocks formal generation when no saved template exists
- draft/resource separation behavior when selecting runs or switching templates

### Existing Checks To Preserve

- keep the existing `frontend/scripts/authoring-smoke.mjs`
- keep backend test coverage green

### Completion Verification

Before claiming the frontend wrap-up complete, run:

- frontend targeted tests
- `npm run lint`
- `npm run build`
- backend tests relevant to API compatibility
- one local smoke flow with the dev server:
  - load template
  - create/select profile
  - dry run
  - generate
  - inspect recent run

## Out of Scope

The following are explicitly out of scope for this wrap-up:

- multi-user login and permissions
- collaborative editing
- workspace or project concepts
- task-center or queue-center UI
- a frontend data-source center
- a full replacement of the current visual language
- a product-style platform shell

## Implementation Guidance

Prefer an incremental frontend refactor over a rewrite.

Suggested order:

1. introduce the new resource and run hooks
2. rewire save/load/preview/generate to the new backend APIs
3. restructure the shell into resource-left / editor-center / inspector-right
4. add minimal profile CRUD
5. add recent-run list and run detail
6. remove or demote legacy-only flows that are no longer the main path

This order preserves momentum, keeps the editor working early, and minimizes the chance of breaking the current workbench before the new backend-backed flows are in place.
