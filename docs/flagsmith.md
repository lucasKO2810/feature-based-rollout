# Flagsmith Rollout Guide

This PoC keeps flag usage deliberately small and visible. Product code depends
on `FeatureFlagProvider`, not on the Flagsmith SDK directly. That gives the app
one place for fallback defaults, request timeouts, identity traits, and future
observability.

## Flag Catalog

| Flag | Used by | Expected value | Safe fallback |
| --- | --- | --- | --- |
| `new_checkout` | `/checkout`, home page | boolean plus optional string value | disabled, `classic` |
| `beta_pricing` | `/pricing`, home page | boolean plus optional string value | disabled, `standard` |
| `welcome_message` | home page, `/flags` | string value | enabled, `Welcome to the Flagsmith PoC.` |

## Local Setup

1. Run the stack.

   ```bash
   docker compose up --build
   ```

2. Create the first local Flagsmith account at http://localhost:8000/signup.

3. Create a project, then copy the environment key for the environment you want
   the app to read.

4. Put the key in `.env`.

   ```bash
   FLAGSMITH_ENVIRONMENT_KEY=your-local-environment-key
   ```

5. Restart the app container.

   ```bash
   docker compose up -d --build app
   ```

The Compose app container talks to Flagsmith through
`http://flagsmith:8000/api/v1/`. If you run `uvicorn` directly on your host,
use `http://localhost:8000/api/v1/` instead.

## Identity And Traits

The demo routes accept an optional `identity` and simple traits:

```bash
curl "http://localhost:8080/flags?identity=alice&plan=pro&country=DE"
```

The app sends these traits to Flagsmith for identity-specific evaluation. In
the SDK call, identities are marked `transient=True` so the PoC can evaluate
targeting rules without storing every demo identity in Flagsmith.

## Local Evaluation

Remote evaluation is the default because it works with a normal environment
key. To try SDK local evaluation, generate a server-side environment key in
Flagsmith and set:

```bash
FLAGSMITH_ENVIRONMENT_KEY=ser.your-server-side-key
FLAGSMITH_ENABLE_LOCAL_EVALUATION=true
```

Local evaluation fetches the environment document and evaluates flags in the
Python process. It is useful when you want lower per-request latency and can use
server-side environment keys safely.

## Operational Guardrails

- Keep fallback defaults in `app/flags.py` conservative.
- Add a test for every code path introduced behind a new flag.
- Give each flag an owner and intended removal date before production rollout.
- Remove stale flags once the rollout is permanent.
- Treat server-side environment keys as secrets. Do not put them in Docker
  images, source control, or Cloud Build substitutions.

