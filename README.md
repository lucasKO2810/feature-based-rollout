# Flagsmith Python Feature Flags PoC

This project demonstrates how to introduce feature flags in a Python service using
Flagsmith. It includes a FastAPI app, local self-hosted Flagsmith with Docker
Compose, tests, documentation, and a Google Cloud Build pipeline that deploys to
Cloud Run.

## What Is Included

- FastAPI service with demo routes: `/`, `/flags`, `/checkout`, `/pricing`,
  and `/healthz`.
- Official Flagsmith Python SDK integration behind a small provider interface.
- Safe fallback defaults when Flagsmith is not configured or temporarily
  unavailable.
- Full local stack with Docker Compose: app, Flagsmith, PostgreSQL, migrations,
  and task processor.
- Pytest and Ruff checks.
- `cloudbuild.yaml` for test, build, push, and Cloud Run deploy.

## Local Quick Start

1. Copy the example environment file.

   ```bash
   cp .env.example .env
   ```

2. Start the local stack.

   ```bash
   docker compose up --build
   ```

3. Open the services.

   - App: http://localhost:8080
   - Flagsmith: http://localhost:8000

4. Create the first Flagsmith user at http://localhost:8000/signup, then create
   a project and development environment.

5. Create these feature flags in Flagsmith:

   | Flag | Type | Suggested default |
   | --- | --- | --- |
   | `new_checkout` | boolean/string value | disabled, value `classic` |
   | `beta_pricing` | boolean/string value | disabled, value `standard` |
   | `welcome_message` | string value | enabled, value `Hello from Flagsmith` |

6. Copy the environment key from Flagsmith into `.env`.

   ```bash
   FLAGSMITH_ENVIRONMENT_KEY=your-local-environment-key
   ```

7. Restart only the app after changing `.env`.

   ```bash
   docker compose up -d --build app
   ```

Now toggle flags in Flagsmith and refresh http://localhost:8080 or call:

```bash
curl "http://localhost:8080/flags?identity=alice&plan=pro&country=DE"
curl "http://localhost:8080/checkout?identity=alice&plan=pro"
curl "http://localhost:8080/pricing?identity=alice&plan=pro"
```

## Running Tests Locally

With Python installed:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
pytest
ruff check .
```

With Docker:

```bash
docker build --target test .
```

## Configuration

| Variable | Purpose | Local default |
| --- | --- | --- |
| `APP_ENV` | App environment label returned by `/healthz`. | `local` |
| `FLAGSMITH_API_URL` | Flagsmith API endpoint. | `http://flagsmith:8000/api/v1/` in Compose |
| `FLAGSMITH_ENVIRONMENT_KEY` | Environment key from Flagsmith. | empty |
| `FLAGSMITH_ENABLE_LOCAL_EVALUATION` | Use SDK local evaluation. Requires a server-side key. | `false` |
| `FLAGSMITH_REQUEST_TIMEOUT_SECONDS` | SDK request timeout. | `2` |

When `FLAGSMITH_ENVIRONMENT_KEY` is empty, the app still works with fallback
defaults. That makes local onboarding and CI predictable.

## Deploying To Cloud Run

The Cloud Build pipeline is in `cloudbuild.yaml`. See
[docs/cloud-run.md](docs/cloud-run.md) for the one-time GCP setup, required IAM,
and example trigger commands.

For a hosted Flagsmith environment, keep:

```text
FLAGSMITH_API_URL=https://edge.api.flagsmith.com/api/v1/
```

For a self-hosted Flagsmith instance, set `_FLAGSMITH_API_URL` in Cloud Build to
that instance's `/api/v1/` endpoint.

## More Docs

- [Flagsmith rollout guide](docs/flagsmith.md)
- [Cloud Run deployment guide](docs/cloud-run.md)

