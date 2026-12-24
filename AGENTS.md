# Development Instructions

## Project Scope

Continue the existing rainfall comparison project.

Preserve M1-M8 as the historical 2020 pilot study.
Implement the full internship assignment through M9-M15.

## Authoritative Requirements

IMD vs IPED.pdf is the primary specification.
Do not expand scientific scope without explicit authorization.

## Scientific Rules

- Preserve original raw datasets.
- Never overwrite historical pilot results without approval.
- Use area-weighted aggregation for IPED-to-IMD regridding.
- Compare datasets using explicitly documented valid masks.
- Use IMD divided by IPED for required mean rainfall ratios.
- Use IPED as the reference for event-agreement metrics.
- Use event thresholds of 2.5, 10, 25 and 65 mm.
- Compute hit rate, false-alarm ratio and F1 at 10 and 25 mm.
- Analyze JJAS, OND and annual rainfall.
- Document assumptions, missing values and numerical tolerances.
- Do not fabricate missing data or scientific results.
- Do not silently resolve ambiguous methodological requirements.

## Development Rules

- Follow the milestone plan.
- Complete essential validation before advancing.
- Use existing dependencies where possible.
- Avoid unnecessary refactoring.
- Maintain reproducible processing and Git checkpoints.
- Keep new multi-year outputs separate from the 2020 pilot outputs.
- Never commit secrets or large NetCDF datasets to Git.
- Do not modify Windows security policies.

## Reporting Rules

Distinguish historical results, newly verified results,
user-confirmed checks and unresolved limitations.

Do not claim tests passed without evidence or explicit user confirmation.

## Working Environment

Windows PowerShell
Python 3.11.9
Project virtual environment: .venv
Git branch: main
