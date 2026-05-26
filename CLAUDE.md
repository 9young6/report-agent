# Project Direction

This repository is in phase one as a single-user, internal report generation tool.

## Product Boundary

- Prioritize backend report-generation capabilities over frontend product packaging.
- Treat the frontend as a thin official workbench for editing templates, running generation, and checking recent results.
- Keep backend APIs stable so other internal shells or programs can call them directly.
- Add extension points at the backend model and API boundaries only when they keep the current phase simple.

## Design Principles

- Start new work from backend capabilities and API design, then decide whether a frontend shell change is necessary.
- Do not introduce multi-user platform abstractions before they are required.
- When there is tension between “build capability” and “build platform”, choose capability.
- Keep phase-one flows narrow: template editing, profile reuse, generation execution, and recent-run visibility.
