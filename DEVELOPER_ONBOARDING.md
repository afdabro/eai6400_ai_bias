# Developer Onboarding

This project uses `uv` for Python environment and dependency management, and the `pre-commit` framework for cross-platform git hooks.

## One-Time Manual Setup

1. Install `uv`.
PowerShell:
```powershell
python -m pip install -U uv

uv --version
```

2. Create the virtual environment and install dependencies.
```powershell
uv venv --python 3.11
uv sync --extra dev
```

3. Install git hooks.
```powershell
uv run pre-commit install
```

## Daily Developer Workflow

1. Pull latest changes.
```powershell
git pull
```

2. Sync dependencies when `pyproject.toml` changes.
```powershell
uv sync --extra dev
```

3. Run checks locally before committing.
```powershell
uv run pre-commit run --all-files
```

4. Commit as usual.
```powershell
git add .
git commit -m "Your message"
```

## Automated Workflow

- On every commit, `pre-commit` runs:
  - `uv run ruff check .`
  - `uv run pytest -q`
- If either command fails, the commit is blocked.

## Troubleshooting

- `uv` not found:
  - Verify installation: `uv --version`
  - Restart terminal after install.
- Hook not running:
  - Verify pre-commit install: `uv run pre-commit install`
  - Run manually: `uv run pre-commit run --all-files`
