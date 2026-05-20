# Cloud Run Deployment Guide

The root `cloudbuild.yaml` runs tests, builds the runtime image, pushes it to
Artifact Registry, and deploys it to Cloud Run.

## One-Time GCP Setup

Set variables for your project.

```bash
export PROJECT_ID="your-gcp-project"
export REGION="europe-west1"
export REPOSITORY="cloud-run"
export SERVICE="flagsmith-python-poc"
gcloud config set project "$PROJECT_ID"
```

Enable required APIs.

```bash
gcloud services enable \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  secretmanager.googleapis.com
```

Create an Artifact Registry Docker repository.

```bash
gcloud artifacts repositories create "$REPOSITORY" \
  --repository-format=docker \
  --location="$REGION"
```

Store the Flagsmith environment key in Secret Manager.

```bash
printf "%s" "your-flagsmith-environment-key" | \
  gcloud secrets create flagsmith-environment-key --data-file=-
```

Grant Cloud Build permission to deploy and write images. Adjust the service
account name if your project uses a custom Cloud Build service account.

```bash
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
CLOUDBUILD_SA="${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com"

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${CLOUDBUILD_SA}" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${CLOUDBUILD_SA}" \
  --role="roles/artifactregistry.writer"

gcloud iam service-accounts add-iam-policy-binding \
  "${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --member="serviceAccount:${CLOUDBUILD_SA}" \
  --role="roles/iam.serviceAccountUser"
```

Grant the Cloud Run runtime service account access to the Flagsmith secret.

```bash
gcloud secrets add-iam-policy-binding flagsmith-environment-key \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

## Manual Deployment

Run Cloud Build from the repo root.

```bash
gcloud builds submit \
  --config=cloudbuild.yaml \
  --substitutions=_REGION="$REGION",_SERVICE="$SERVICE",_AR_REPOSITORY="$REPOSITORY"
```

To deploy against a self-hosted Flagsmith API, override `_FLAGSMITH_API_URL`.

```bash
gcloud builds submit \
  --config=cloudbuild.yaml \
  --substitutions=_REGION="$REGION",_FLAGSMITH_API_URL="https://flagsmith.example.com/api/v1/"
```

## Trigger Setup

Create a Cloud Build trigger connected to your Git repository and point it at
`cloudbuild.yaml`. Recommended trigger substitutions:

```text
_REGION=europe-west1
_SERVICE=flagsmith-python-poc
_AR_REPOSITORY=cloud-run
_IMAGE=flagsmith-python-poc
_FLAGSMITH_API_URL=https://edge.api.flagsmith.com/api/v1/
_FLAGSMITH_ENVIRONMENT_KEY_SECRET=flagsmith-environment-key
_FLAGS_LOCAL_EVALUATION=false
```

If `_FLAGS_LOCAL_EVALUATION=true`, use a server-side Flagsmith environment key
in Secret Manager.

