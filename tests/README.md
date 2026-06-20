# Backend Testing

The backend test suite uses pytest.

Test categories:

- `unit`: isolated domain and service tests.
- `api`: FastAPI route contract tests through `TestClient`.
- `integration`: cross-component tests using fake infrastructure or external services.

Commands:

```powershell
$env:PYTHONPATH = "src"
py -3.11 -m pytest
py -3.11 -m pytest -m api
py -3.11 -m pytest -m integration
```

Integration tests should stay deterministic by default. Tests that require real infrastructure should be opt-in with environment variables and should not run in CI unless the service is explicitly started.
