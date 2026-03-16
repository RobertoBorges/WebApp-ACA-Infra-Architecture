# Meeting Preparation: Azure Container App + SSO Architecture
**Organizer:** Baktash | **Format:** Microsoft Teams | **Duration:** 2–3 hours consultation

---

## Meeting Objectives (Agenda Summary)

1. **Validate architecture** (Azure Container Apps) or propose alternatives
2. **Understand Azure container ecosystem** and static components
3. **PoC test** of the architecture including SSO (non-production)
4. **Roles & access management** for container modification
5. **Cost understanding**

---

## 1. Architecture Validation: Azure Container Apps vs Alternatives

### Architecture Diagrams

#### Option A: Azure Container Apps with Easy Auth SSO
![Option A — Azure Container Apps with Easy Auth SSO](diagram_container_apps.png)

#### Option B: Azure App Service for Containers with SSO
![Option B — Azure App Service for Containers with SSO](diagram_app_service.png)

---

### Option A: Azure Container Apps (ACA) ✅ Good fit
- **Fully managed**, serverless container platform (abstracts Kubernetes)
- Built-in **"Easy Auth"** supports SSO with Microsoft Entra ID (Azure AD), GitHub, Google, OpenID Connect
- SSO sits **at the ingress layer** (upstream, not inside the container) — matches your requirement
- Scale-to-zero capability (cost savings when idle)
- Event-driven scaling

### Option B: Azure App Service (for Containers) ✅ Simpler alternative
- **Easiest SSO integration** of all options — built-in, turnkey
- Fully managed PaaS, zero Kubernetes knowledge required
- Best for a **single web container** with straightforward SSO needs
- Staging slots, custom domains, SSL built-in
- ⚠️ Less flexible for non-HTTP or event-driven workloads

### Option C: Azure Kubernetes Service (AKS) ⚠️ Likely overkill
- Full Kubernetes API — maximum flexibility
- SSO requires **manual configuration** (NGINX Ingress + OIDC, or API Management)
- **High operational overhead** for a single container scenario
- Best for complex multi-service architectures

### 💡 Recommendation to discuss with CSA
| Criteria               | App Service     | Container Apps  | AKS            |
|------------------------|-----------------|-----------------|----------------|
| SSO ease               | ⭐⭐⭐ Easiest   | ⭐⭐ Good        | ⭐ Manual       |
| Management overhead    | ⭐⭐⭐ Lowest    | ⭐⭐ Low         | ⭐ High         |
| Flexibility            | ⭐ Limited      | ⭐⭐ Good        | ⭐⭐⭐ Full      |
| Cost (single container)| ⭐⭐⭐ Lowest    | ⭐⭐ Competitive | ⭐ Most expensive|
| Scale-to-zero          | ❌ No           | ✅ Yes          | ❌ No (by default)|

**Key question for the CSA:** Given a single container with upstream SSO, is Azure Container Apps the right choice, or would App Service for Containers be simpler and cheaper?

---

## 2. Azure Container Ecosystem — Key Components

### Container Apps Environment
- **Managed Environment:** Logical boundary grouping Container Apps (shared VNet, logging, Dapr)
- **Container App:** The actual app running your container image
- **Revisions:** Immutable snapshots of a Container App version (enables blue/green deployment)
- **Replicas:** Instances of a revision (horizontal scaling)

### Key Infrastructure Components
| Component                   | Role                                              |
|-----------------------------|---------------------------------------------------|
| **Azure Container Registry (ACR)** | Stores your Docker/OCI images                |
| **Container Apps Environment**     | Hosting environment (networking, logging)     |
| **Container App**                  | Your running application                      |
| **Ingress**                        | HTTP/TCP routing, HTTPS termination, Easy Auth|
| **Managed Identity**               | Passwordless auth to Azure services           |
| **Azure Key Vault**                | Secrets management                            |
| **Azure Monitor / Log Analytics**  | Logging and monitoring                        |

### Static Components (always present)
- Container Apps **Environment** (the managed Kubernetes cluster underneath)
- **ACR** (image storage)
- **VNet** (if using custom networking)
- **Log Analytics Workspace** (for logs)

---

## 3. SSO Architecture — "Easy Auth" (Built-in Authentication)

### How it works (upstream, not in the container)
```
User → HTTPS → [Easy Auth / Ingress Layer] → [Your Container]
                      ↕
              Microsoft Entra ID (Azure AD)
              or other Identity Provider
```

**The SSO is handled BEFORE the request reaches your container** — exactly what the team wants.

### Setup Steps (for PoC)
1. Create a **Container App** in the Azure Portal
2. Go to **Security > Authentication**
3. Click **Add identity provider** → select **Microsoft Entra ID**
4. Azure auto-creates an App Registration (or use existing)
5. Set **"Require authentication"** for unauthenticated requests
6. Save → SSO is active

### What your container receives
- HTTP headers injected by Easy Auth:
  - `X-MS-CLIENT-PRINCIPAL` — Base64-encoded user claims
  - `X-MS-CLIENT-PRINCIPAL-ID` — User object ID
  - `X-MS-CLIENT-PRINCIPAL-NAME` — User email/UPN
- **No SDK or code changes needed** in the container

### Questions to ask the CSA
- [ ] Can we use Easy Auth for our specific IdP requirements?
- [ ] Do we need to restrict access to specific Entra ID groups/roles?
- [ ] Should we use server-directed flow (redirect) or client-directed flow (token)?
- [ ] Do we need token store configuration (Azure Blob Storage for scaling)?

---

## 4. Roles & Access Management (RBAC)

### Built-in Roles for Container Apps
| Role                         | Permissions                                          |
|------------------------------|------------------------------------------------------|
| **Container Apps Contributor** | Full management: create, update, delete, scale     |
| **Container Apps Operator**    | Operational tasks: scale, restart (no config changes)|
| **Reader**                     | Read-only access to Container App resources        |

### Key RBAC Permissions (Microsoft.App provider)
- `Microsoft.App/containerApps/read` — View Container Apps
- `Microsoft.App/containerApps/write` — Create/update Container Apps
- `Microsoft.App/containerApps/delete` — Delete Container Apps

### For someone to modify/update the container:
1. Assign **Container Apps Contributor** at the resource group or app level
2. Grant **AcrPush** role on ACR (to push new images)
3. Optionally, use **Managed Identity** for CI/CD pipeline deployments

### Custom Roles
If built-in roles are too broad, create a custom role with only the needed permissions (e.g., allow `write` but not `delete`).

### Questions to ask the CSA
- [ ] What's the recommended RBAC setup for a small team (dev + ops)?
- [ ] Should we use Managed Identity for CI/CD deployments?
- [ ] How to set up ACR permissions alongside Container Apps permissions?
- [ ] ABAC (Attribute-Based Access Control) for ACR repository-level access?

---

## 5. Cost Estimation

### Consumption Plan (Pay-as-you-go) — Recommended for starting out

**Free Monthly Grants (included every month):**
- 180,000 vCPU-seconds (~50 hours of 1 vCPU)
- 360,000 GiB-seconds (~100 hours of 1 GiB)
- 2 million HTTP requests

**Beyond free tier:**
| Resource      | Rate                          |
|---------------|-------------------------------|
| vCPU          | ~$0.000024 / vCPU-second      |
| Memory        | ~$0.0000025 / GiB-second      |
| HTTP Requests | $0.40 / million requests      |

### Example: Single container running 24/7 (1 vCPU, 2 GiB RAM, 10M requests/month)
| Line item     | Monthly cost |
|---------------|-------------|
| vCPU          | ~$62        |
| Memory        | ~$13        |
| HTTP requests | ~$3.20      |
| **Total**     | **~$78/month (~$940/year)** |

### Additional costs to consider
- **Azure Container Registry (ACR):** Basic tier ~$5/month, Standard ~$20/month
- **Log Analytics:** ~$2.76/GB ingested
- **Custom domain / SSL:** Included with Container Apps
- **VNet integration:** May add networking costs

### Cost-saving tips
- **Scale-to-zero** if the app is not used 24/7 (significant savings)
- Use the **Consumption plan** for variable workloads
- The free tier covers light usage entirely

### Questions to ask the CSA
- [ ] Given our expected traffic, Consumption vs Dedicated plan?
- [ ] Any hidden costs (networking, egress, logging)?
- [ ] Can we set up budget alerts and cost caps?

---

## Pre-Meeting Checklist

### Information to gather before the meeting
- [ ] What container image will be deployed? (technology, size, ports)
- [ ] What IdP will be used for SSO? (Microsoft Entra ID, custom OIDC?)
- [ ] Expected traffic volume and usage patterns (24/7 or business hours?)
- [ ] Existing Azure subscription and resource group setup?
- [ ] Any compliance or security requirements (VNet isolation, private endpoints)?
- [ ] Who needs access to modify the container? (team size, roles)
- [ ] CI/CD pipeline planned? (GitHub Actions, Azure DevOps?)

### Questions to bring to the CSA
1. Is Azure Container Apps the right service, or would App Service for Containers be simpler for our use case?
2. Can you walk us through the Easy Auth setup for our specific IdP?
3. What's the recommended architecture diagram for our scenario?
4. What RBAC roles should we assign for our team?
5. Can we do a live PoC during the session?
6. What are the realistic monthly costs for our usage pattern?
7. What's the deployment workflow? (ACR push → revision update)

---

## Useful Links

- [Azure Container Apps Documentation](https://learn.microsoft.com/en-us/azure/container-apps/)
- [Easy Auth (Built-in Authentication)](https://learn.microsoft.com/en-us/azure/container-apps/authentication)
- [Enable SSO with Entra ID](https://learn.microsoft.com/en-us/azure/container-apps/authentication-entra)
- [Container Apps Pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/)
- [Azure Pricing Calculator](https://azure.microsoft.com/en-us/pricing/calculator/)
- [RBAC Permissions for Containers](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/containers)
- [Compare Container Options (ACA vs AKS vs App Service)](https://learn.microsoft.com/en-us/azure/container-apps/compare-options)
- [Bicep Sample: Easy Auth with Entra ID](https://github.com/Azure-Samples/containerapps-builtinauth-bicep)
