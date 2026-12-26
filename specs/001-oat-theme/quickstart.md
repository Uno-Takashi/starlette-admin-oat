# Quickstart: Oat theme for starlette-admin

## Develop

```bash
devcontainer up --workspace-folder .
devcontainer exec --workspace-folder . uv run pytest                       # parallel by default (-n auto)
devcontainer exec --workspace-folder . uv run nox                          # every supported Python
devcontainer exec --workspace-folder . npm --prefix frontend run check     # the vendored files
```

## See it

```bash
uv run python example/app.py
```

Run it in VS Code inside the container, which forwards the port, or outside of it. Open http://localhost:8000/admin/ and
sign in as `admin` with the password `admin`.

## Validate the stories

| Story | Check |
|---|---|
| US1 | Open Books, Samples and Widgets, in light and dark mode, on a wide window and a narrow one |
| US2 | Books: edit a cell, publish a row, filter, import a file. A book: choose another author |
| US3 | `ACCENT=teal BASE=slate RADIUS=0.5rem uv run python example/app.py` |
| US4 | `uv run pytest tests/unit/test_styles.py` |
