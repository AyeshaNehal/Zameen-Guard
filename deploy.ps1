<#
.SYNOPSIS
One-command Cloud Run deployment script for Zameen-Guard using Google Cloud credits.

.EXAMPLE
.\deploy.ps1 -ProjectId "your-gcp-project-id" -Region "us-central1"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectId,
    [string]$Region = "us-central1",
    [string]$ServiceName = "zameen-guard",
    [string]$ModelFast = "gemini-2.5-flash",
    [string]$ModelSmart = "gemini-2.5-pro",
    [string]$GeminiApiKey = ""
)

$ErrorActionPreference = "Stop"
$BucketName = "$ProjectId-zameen-docs"

Write-Host "Configuring Google Cloud project: $ProjectId ($Region)" -ForegroundColor Green
gcloud config set project $ProjectId

Write-Host "Enabling required Google Cloud APIs..." -ForegroundColor Cyan
gcloud services enable `
    run.googleapis.com `
    cloudbuild.googleapis.com `
    artifactregistry.googleapis.com `
    firestore.googleapis.com `
    storage.googleapis.com `
    texttospeech.googleapis.com `
    aiplatform.googleapis.com

Write-Host "Ensuring Cloud Storage bucket gs://$BucketName exists..." -ForegroundColor Cyan
gcloud storage buckets create "gs://$BucketName" --location=$Region 2>$null

$envVars = "STORAGE_BACKEND=gcp,GOOGLE_CLOUD_PROJECT=$ProjectId,GOOGLE_CLOUD_LOCATION=$Region,BUCKET=$BucketName,MODEL_FAST=$ModelFast,MODEL_SMART=$ModelSmart"
if ($GeminiApiKey) {
    $envVars += ",GEMINI_API_KEY=$GeminiApiKey,GOOGLE_GENAI_USE_VERTEXAI=false"
} else {
    $envVars += ",GOOGLE_GENAI_USE_VERTEXAI=true"
}

Write-Host "Deploying $ServiceName to Cloud Run..." -ForegroundColor Green
gcloud run deploy $ServiceName `
    --source . `
    --region $Region `
    --allow-unauthenticated `
    --min-instances 1 `
    --set-env-vars $envVars

Write-Host "Deployment complete!" -ForegroundColor Green
