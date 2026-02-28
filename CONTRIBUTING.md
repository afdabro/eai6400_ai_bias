# Contributing

Thanks for contributing to `eai6400_ai_bias`.

This document covers the contribution process.  
For one-time local environment and tool setup, use [DEVELOPER_ONBOARDING.md](DEVELOPER_ONBOARDING.md).

## Scope of Contributions

Use this repository for work related to AI bias analytics, including:
- Data analysis utilities
- Model evaluation and fairness analysis helpers
- Tests, documentation, and quality improvements

## Contribution Workflow

1. Create a focused branch from the latest default branch.
2. Make small, coherent changes with clear intent.
3. Ensure dependencies are synced:
```powershell
uv sync --extra dev
```
4. Run local checks before opening a PR:
```powershell
uv run pre-commit run --all-files
```
5. Commit with clear, descriptive messages.
6. Open a PR with:
- What changed
- Why it changed
- How it was validated

## Quality Expectations

- Keep code readable, typed where practical, and tested.
- Add or update tests for behavioral changes.
- Keep documentation aligned with code and workflow changes.
- Avoid committing generated artifacts, local environment files, or raw sensitive data.

## Pull Request Checklist

- Changes are scoped and understandable.
- Tests and lint checks pass locally.
- New behavior is covered by tests.
- Documentation is updated when relevant.

## Communication

If requirements are ambiguous, document assumptions in the PR description and call out tradeoffs explicitly.
