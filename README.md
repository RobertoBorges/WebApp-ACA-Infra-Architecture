# Azure Container Hosting with SSO — Infrastructure as Code

This repository provides **Bicep templates** and **GitLab CI/CD pipelines** for deploying a containerized application on Azure with **Single Sign-On (SSO)** using Microsoft Entra ID (Azure AD) **Easy Auth** — authentication handled upstream, not inside your container.

## Two Architecture Options

| | Option A: Container Apps | Option B: App Service |
|---|---|---|
| **Best for** | Event-driven, scale-to-zero | Traditional web apps |
| **SSO** | Easy Auth (built-in) | Easy Auth (built-in) |
| **Scaling** | 0 to N replicas (auto) | Always-on, auto-scale |
| **Cost** | Pay-per-use + free tier | Fixed plan (from ~$13/mo) |
| **Complexity** | Low-moderate | Lowest |
| **Folder** | `infra/container-apps/` | `infra/app-service/` |

---

## Architecture Diagrams

### Option A: Azure Container Apps with Easy Auth SSO (Recommended)

![Option A — Azure Container Apps with Easy Auth SSO](diagram_container_apps.png)

### Option B: Azure App Service for Containers with SSO

![Option B — Azure App Service for Containers with SSO](diagram_app_service.png)

---

## Repository Structure

```
├── infra/
│   ├── container-apps/
│   │   ├── main.bicep            # Container Apps + Easy Auth SSO
│   │   ├── parameters.json       # Environment parameters
│   │   └── .gitlab-ci.yml        # GitLab CI/CD pipeline
│   └── app-service/
│       ├── main.bicep            # App Service + Easy Auth SSO
│       ├── parameters.json       # Environment parameters
│       └── .gitlab-ci.yml        # GitLab CI/CD pipeline
├── diagram_container_apps.png    # Architecture diagram (Option A)
├── diagram_app_service.png       # Architecture diagram (Option B)
├── meeting-prep-azure-container-sso.md  # Meeting preparation notes
└── README.md                     # This file
```

---

## Prerequisites

### Tools Required
- [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli) (v2.50+)
- [Bicep CLI](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/install) (included with Azure CLI)
- A GitLab account with CI/CD enabled

### Azure Requirements
- An **Azure Subscription** with Contributor access
- Permission to create **App Registrations** in Microsoft Entra ID
- Permission to create **Service Principals**

---

## Step 1: Azure Setup — Entra ID App Registration (SSO)

This creates the identity provider configuration that enables SSO.

### 1.1 Create the App Registration

```bash
# Login to Azure
az login

# Create the App Registration
az ad app create \
  --display-name "MyApp SSO" \
  --sign-in-audience AzureADMyOrg \
  --web-redirect-uris \
    "https://<YOUR_APP_URL>/.auth/login/aad/callback" \
  --query appId --output tsv
```

> **Note:** You will update the redirect URI after deployment once you know the actual app URL.

### 1.2 Create a Client Secret

```bash
# Replace <APP_ID> with the appId from the previous step
az ad app credential reset \
  --id <APP_ID> \
  --display-name "gitlab-cicd" \
  --query password --output tsv
```

**Save these values — you'll need them:**
| Value | Where to find it |
|-------|-------------------|
| `Client ID (appId)` | Output of `az ad app create` |
| `Client Secret` | Output of `az ad app credential reset` |
| `Tenant ID` | `az account show --query tenantId -o tsv` |

### 1.3 Configure API Permissions (Optional)

If your app needs to read user profile information:

```bash
# Add Microsoft Graph User.Read permission
az ad app permission add \
  --id <APP_ID> \
  --api 00000003-0000-0000-c000-000000000000 \
  --api-permissions e1fe6dd8-ba31-4d61-89e7-88639da4683d=Scope

# Grant admin consent (requires admin role)
az ad app permission admin-consent --id <APP_ID>
```

---

## Step 2: Azure Setup — Service Principal for GitLab CI/CD

GitLab needs a Service Principal to authenticate with Azure and deploy resources.

### 2.1 Create the Service Principal

```bash
# Set your variables
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
RG_NAME="rg-myapp-prod"

# Create resource group
az group create --name $RG_NAME --location canadacentral

# Create Service Principal with Contributor role on the resource group
az ad sp create-for-rbac \
  --name "gitlab-deployer-myapp" \
  --role Contributor \
  --scopes /subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG_NAME \
  --query '{clientId:appId, clientSecret:password, tenantId:tenant}' \
  --output json
```

### 2.2 Grant Additional Permissions

The Service Principal also needs the **User Access Administrator** role to assign RBAC roles (e.g., AcrPull, Key Vault access):

```bash
az role assignment create \
  --assignee <SP_CLIENT_ID> \
  --role "User Access Administrator" \
  --scope /subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG_NAME
```

---

## Step 3: GitLab Setup

### 3.1 Create or Use an Existing GitLab Project

Push this repository to your GitLab project:

```bash
git init
git remote add origin https://gitlab.com/<YOUR_GROUP>/<YOUR_PROJECT>.git
git add .
git commit -m "Initial commit: Azure IaC with SSO"
git push -u origin main
```

### 3.2 Configure CI/CD Variables

Go to **GitLab → Your Project → Settings → CI/CD → Variables** and add:

| Variable | Value | Protected | Masked |
|----------|-------|-----------|--------|
| `AZURE_CLIENT_ID` | Service Principal appId | ✅ | ❌ |
| `AZURE_CLIENT_SECRET` | Service Principal password | ✅ | ✅ |
| `AZURE_TENANT_ID` | Your Entra ID Tenant ID | ✅ | ❌ |
| `AZURE_SUBSCRIPTION_ID` | Your Azure Subscription ID | ✅ | ❌ |
| `AZURE_RG_NAME` | Resource Group name (e.g. `rg-myapp-prod`) | ✅ | ❌ |
| `AZURE_LOCATION` | Azure region (e.g. `canadacentral`) | ✅ | ❌ |
| `ENTRA_CLIENT_ID` | App Registration Client ID (from Step 1) | ✅ | ❌ |
| `ENTRA_CLIENT_SECRET` | App Registration Client Secret (from Step 1) | ✅ | ✅ |
| `APP_NAME` | Application name (e.g. `myapp`) | ✅ | ❌ |

> ⚠️ **Important:** Mark `AZURE_CLIENT_SECRET` and `ENTRA_CLIENT_SECRET` as **Masked** to prevent them from appearing in CI/CD logs.

### 3.3 Choose Your Architecture & Set the Pipeline File

GitLab uses a single `.gitlab-ci.yml` at the repo root by default. **Copy the pipeline for your chosen architecture:**

**For Option A (Container Apps):**
```bash
cp infra/container-apps/.gitlab-ci.yml .gitlab-ci.yml
```

**For Option B (App Service):**
```bash
cp infra/app-service/.gitlab-ci.yml .gitlab-ci.yml
```

> **Tip:** You can also configure the CI/CD config file path in **Settings → CI/CD → General pipelines → CI/CD configuration file** to point directly at `infra/container-apps/.gitlab-ci.yml` or `infra/app-service/.gitlab-ci.yml`.

---

## Step 4: Deploy

### Option A: Deploy via GitLab CI/CD (Recommended)

Simply push to the `main` branch — the pipeline will run automatically:

```bash
git add .
git commit -m "Deploy infrastructure"
git push origin main
```

The pipeline runs 4 stages:
1. **validate** — Checks Bicep syntax and validates against Azure
2. **what-if** — Shows what resources will be created/modified
3. **deploy** — Deploys the infrastructure to Azure
4. **build-push** — Builds your Docker image and deploys it (if Dockerfile/source changed)

### Option B: Deploy Manually (Local CLI)

If you prefer to deploy from your local machine:

```bash
# Login
az login
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
RG_NAME="rg-myapp-prod"
LOCATION="canadacentral"

# ─── For Container Apps ───
az deployment group create \
  --resource-group $RG_NAME \
  --template-file infra/container-apps/main.bicep \
  --parameters @infra/container-apps/parameters.json \
  --parameters appName=myapp \
               entraClientId="<YOUR_CLIENT_ID>" \
               entraClientSecret="<YOUR_CLIENT_SECRET>" \
               entraTenantId="<YOUR_TENANT_ID>" \
               location=$LOCATION

# ─── For App Service ───
az deployment group create \
  --resource-group $RG_NAME \
  --template-file infra/app-service/main.bicep \
  --parameters @infra/app-service/parameters.json \
  --parameters appName=myapp \
               entraClientId="<YOUR_CLIENT_ID>" \
               entraClientSecret="<YOUR_CLIENT_SECRET>" \
               entraTenantId="<YOUR_TENANT_ID>" \
               location=$LOCATION
```

---

## Step 5: Post-Deployment — Update Redirect URI

After deployment, update the Entra ID App Registration with the actual app URL:

```bash
# Get the app URL from deployment outputs
# Container Apps:
APP_URL=$(az deployment group show --resource-group $RG_NAME --name main \
  --query properties.outputs.containerAppUrl.value -o tsv)

# App Service:
APP_URL=$(az deployment group show --resource-group $RG_NAME --name main \
  --query properties.outputs.webAppUrl.value -o tsv)

# Update the redirect URI
az ad app update \
  --id <ENTRA_CLIENT_ID> \
  --web-redirect-uris "${APP_URL}/.auth/login/aad/callback"
```

---

## Step 6: Push Your Container Image

### Using ACR Build (from GitLab or locally)

```bash
# Get ACR name from outputs
ACR_NAME=$(az deployment group show --resource-group $RG_NAME --name main \
  --query properties.outputs.acrName.value -o tsv)

# Build & push (ACR does the build server-side — no local Docker needed)
az acr build --registry $ACR_NAME --image myapp:v1 --file Dockerfile .

# Update the container (Container Apps)
az containerapp update \
  --name ca-myapp \
  --resource-group $RG_NAME \
  --image "${ACR_NAME}.azurecr.io/myapp:v1"

# Update the container (App Service)
az webapp config container set \
  --name <WEBAPP_NAME> \
  --resource-group $RG_NAME \
  --container-image-name "${ACR_NAME}.azurecr.io/myapp:v1"
```

---

## What Gets Deployed

### Option A: Container Apps
| Resource | Purpose |
|----------|---------|
| **User-Assigned Managed Identity** | Passwordless auth to ACR & Key Vault |
| **Azure Container Registry (Basic)** | Stores Docker images |
| **Log Analytics Workspace** | Centralized logging |
| **Key Vault** | Secrets management |
| **Container Apps Environment** | Managed hosting environment |
| **Container App + Easy Auth** | Your app with SSO |

### Option B: App Service
| Resource | Purpose |
|----------|---------|
| **User-Assigned Managed Identity** | Passwordless auth to ACR & Key Vault |
| **Azure Container Registry (Basic)** | Stores Docker images |
| **Log Analytics Workspace** | Centralized logging |
| **Key Vault** | Secrets management |
| **App Service Plan (Linux, B1)** | Compute for your app |
| **App Service + Easy Auth** | Your app with SSO |
| **Diagnostic Settings** | Logs to Log Analytics |

---

## SSO Flow (How Easy Auth Works)

```
User → HTTPS → [Easy Auth Layer] → [Your Container]
                     ↕
            Microsoft Entra ID

1. User accesses your app URL
2. Easy Auth intercepts → redirects to Entra ID login
3. User authenticates with Entra ID (SSO)
4. Entra ID returns auth token to Easy Auth
5. Easy Auth injects user info as HTTP headers:
   - X-MS-CLIENT-PRINCIPAL        (base64 claims)
   - X-MS-CLIENT-PRINCIPAL-ID     (user object ID)
   - X-MS-CLIENT-PRINCIPAL-NAME   (user email/UPN)
6. Your container receives the authenticated request
```

**Your container does NOT need any authentication code.** Just read the headers if you need user info.

---

## Customization

### Change Container Resources (Container Apps)
Edit `parameters.json`:
```json
{
  "cpuCores": { "value": "1.0" },
  "memorySize": { "value": "2Gi" },
  "minReplicas": { "value": 1 },
  "maxReplicas": { "value": 5 }
}
```

### Change App Service Plan Size
Edit `parameters.json`:
```json
{
  "appServicePlanSku": { "value": "S1" }
}
```

Available SKUs: `B1`, `B2`, `B3`, `S1`, `S2`, `S3`, `P1v3`, `P2v3`, `P3v3`

### Restrict SSO to Specific Users/Groups
After deployment, go to the **Entra ID App Registration → Enterprise Application** and enable **User Assignment Required**. Then assign specific users or groups.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `403 Forbidden` after login | Check the redirect URI matches your app URL exactly |
| `AADSTS50011: Reply URL mismatch` | Update redirect URI in App Registration (Step 5) |
| Container not pulling from ACR | Verify Managed Identity has `AcrPull` role on the ACR |
| Pipeline fails at `az login` | Check GitLab CI/CD variables are correct and not expired |
| Easy Auth not redirecting | Ensure `platform.enabled = true` in auth config |
| `401 Unauthorized` API calls | Add your API's audience to `allowedAudiences` in Bicep |

---

## Estimated Monthly Costs

### Container Apps (Consumption Plan)
| Component | Cost |
|-----------|------|
| Free tier (180K vCPU-sec, 360K GiB-sec, 2M requests) | **$0** |
| 1 vCPU + 2 GiB always-on | ~$78/month |
| ACR Basic | ~$5/month |
| Log Analytics (1 GB/day) | ~$2.76/month |

### App Service
| Component | Cost |
|-----------|------|
| B1 plan (1 core, 1.75 GB) | ~$13/month |
| S1 plan (1 core, 1.75 GB) | ~$69/month |
| ACR Basic | ~$5/month |
| Log Analytics (1 GB/day) | ~$2.76/month |

> Use the [Azure Pricing Calculator](https://azure.microsoft.com/en-us/pricing/calculator/) for precise estimates.

---

## Useful Links

- [Azure Container Apps Docs](https://learn.microsoft.com/en-us/azure/container-apps/)
- [App Service for Containers Docs](https://learn.microsoft.com/en-us/azure/app-service/quickstart-custom-container)
- [Easy Auth Documentation](https://learn.microsoft.com/en-us/azure/container-apps/authentication)
- [Bicep Language Reference](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/)
- [GitLab CI/CD with Azure](https://docs.gitlab.com/ee/ci/cloud_deployment/index.html)
- [Azure Pricing Calculator](https://azure.microsoft.com/en-us/pricing/calculator/)
