# Hébergement de conteneurs Azure avec SSO — Infrastructure as Code

Ce dépôt fournit des **modèles Bicep** et des **pipelines CI/CD GitLab** pour déployer une application conteneurisée sur Azure avec **Single Sign-On (SSO)** utilisant Microsoft Entra ID (Azure AD) **Easy Auth** — l'authentification est gérée en amont, pas à l'intérieur de votre conteneur.

## Deux options d'architecture

| | Option A : Container Apps | Option B : App Service |
|---|---|---|
| **Idéal pour** | Piloté par les événements, mise à l'échelle à zéro | Applications web traditionnelles |
| **SSO** | Easy Auth (intégré) | Easy Auth (intégré) |
| **Mise à l'échelle** | 0 à N réplicas (automatique) | Toujours actif, mise à l'échelle automatique |
| **Coût** | Paiement à l'utilisation + niveau gratuit | Plan fixe (à partir de ~13 $/mois) |
| **Complexité** | Faible à modérée | La plus faible |
| **Dossier** | `infra/container-apps/` | `infra/app-service/` |

---

## Diagrammes d'architecture

### Option A : Azure Container Apps avec SSO Easy Auth (Recommandé)

![Option A — Azure Container Apps avec SSO Easy Auth](diagram_container_apps.png)

### Option B : Azure App Service pour les conteneurs avec SSO

![Option B — Azure App Service pour les conteneurs avec SSO](diagram_app_service.png)

---

## Structure du dépôt

```
├── infra/
│   ├── container-apps/
│   │   ├── main.bicep            # Container Apps + SSO Easy Auth
│   │   ├── parameters.json       # Paramètres d'environnement
│   │   └── .gitlab-ci.yml        # Pipeline CI/CD GitLab
│   └── app-service/
│       ├── main.bicep            # App Service + SSO Easy Auth
│       ├── parameters.json       # Paramètres d'environnement
│       └── .gitlab-ci.yml        # Pipeline CI/CD GitLab
├── diagram_container_apps.png    # Diagramme d'architecture (Option A)
├── diagram_app_service.png       # Diagramme d'architecture (Option B)
├── meeting-prep-azure-container-sso.md  # Notes de préparation de réunion
└── README.md                     # Ce fichier
```

---

## Prérequis

### Outils requis
- [Azure CLI](https://learn.microsoft.com/fr-fr/cli/azure/install-azure-cli) (v2.50+)
- [Bicep CLI](https://learn.microsoft.com/fr-fr/azure/azure-resource-manager/bicep/install) (inclus avec Azure CLI)
- Un compte GitLab avec CI/CD activé

### Exigences Azure
- Un **abonnement Azure** avec accès Contributeur
- Permission de créer des **inscriptions d'applications** dans Microsoft Entra ID
- Permission de créer des **principaux de service**

---

## Étape 1 : Configuration Azure — Inscription d'application Entra ID (SSO)

Ceci crée la configuration du fournisseur d'identité qui active le SSO.

### 1.1 Créer l'inscription d'application

```bash
# Se connecter à Azure
az login

# Créer l'inscription d'application
az ad app create \
  --display-name "MyApp SSO" \
  --sign-in-audience AzureADMyOrg \
  --web-redirect-uris \
    "https://<VOTRE_URL_APP>/.auth/login/aad/callback" \
  --query appId --output tsv
```

> **Remarque :** Vous mettrez à jour l'URI de redirection après le déploiement, une fois l'URL réelle de l'application connue.

### 1.2 Créer un secret client

```bash
# Remplacez <APP_ID> par l'appId de l'étape précédente
az ad app credential reset \
  --id <APP_ID> \
  --display-name "gitlab-cicd" \
  --query password --output tsv
```

**Conservez ces valeurs — vous en aurez besoin :**
| Valeur | Où la trouver |
|--------|---------------|
| `Client ID (appId)` | Sortie de `az ad app create` |
| `Client Secret` | Sortie de `az ad app credential reset` |
| `Tenant ID` | `az account show --query tenantId -o tsv` |

### 1.3 Configurer les permissions d'API (Optionnel)

Si votre application doit lire les informations du profil utilisateur :

```bash
# Ajouter la permission Microsoft Graph User.Read
az ad app permission add \
  --id <APP_ID> \
  --api 00000003-0000-0000-c000-000000000000 \
  --api-permissions e1fe6dd8-ba31-4d61-89e7-88639da4683d=Scope

# Accorder le consentement administrateur (nécessite un rôle administrateur)
az ad app permission admin-consent --id <APP_ID>
```

---

## Étape 2 : Configuration Azure — Principal de service pour GitLab CI/CD

GitLab a besoin d'un principal de service pour s'authentifier auprès d'Azure et déployer les ressources.

### 2.1 Créer le principal de service

```bash
# Définir vos variables
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
RG_NAME="rg-myapp-prod"

# Créer le groupe de ressources
az group create --name $RG_NAME --location canadacentral

# Créer le principal de service avec le rôle Contributeur sur le groupe de ressources
az ad sp create-for-rbac \
  --name "gitlab-deployer-myapp" \
  --role Contributor \
  --scopes /subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG_NAME \
  --query '{clientId:appId, clientSecret:password, tenantId:tenant}' \
  --output json
```

### 2.2 Accorder des permissions supplémentaires

Le principal de service a également besoin du rôle **User Access Administrator** pour attribuer des rôles RBAC (par ex. AcrPull, accès Key Vault) :

```bash
az role assignment create \
  --assignee <SP_CLIENT_ID> \
  --role "User Access Administrator" \
  --scope /subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RG_NAME
```

---

## Étape 3 : Configuration GitLab

### 3.1 Créer ou utiliser un projet GitLab existant

Poussez ce dépôt vers votre projet GitLab :

```bash
git init
git remote add origin https://gitlab.com/<VOTRE_GROUPE>/<VOTRE_PROJET>.git
git add .
git commit -m "Commit initial : IaC Azure avec SSO"
git push -u origin main
```

### 3.2 Configurer les variables CI/CD

Allez dans **GitLab → Votre projet → Paramètres → CI/CD → Variables** et ajoutez :

| Variable | Valeur | Protégée | Masquée |
|----------|--------|----------|---------|
| `AZURE_CLIENT_ID` | appId du principal de service | ✅ | ❌ |
| `AZURE_CLIENT_SECRET` | Mot de passe du principal de service | ✅ | ✅ |
| `AZURE_TENANT_ID` | Votre ID de locataire Entra ID | ✅ | ❌ |
| `AZURE_SUBSCRIPTION_ID` | Votre ID d'abonnement Azure | ✅ | ❌ |
| `AZURE_RG_NAME` | Nom du groupe de ressources (ex. `rg-myapp-prod`) | ✅ | ❌ |
| `AZURE_LOCATION` | Région Azure (ex. `canadacentral`) | ✅ | ❌ |
| `ENTRA_CLIENT_ID` | Client ID de l'inscription d'application (de l'étape 1) | ✅ | ❌ |
| `ENTRA_CLIENT_SECRET` | Secret client de l'inscription d'application (de l'étape 1) | ✅ | ✅ |
| `APP_NAME` | Nom de l'application (ex. `myapp`) | ✅ | ❌ |

> ⚠️ **Important :** Marquez `AZURE_CLIENT_SECRET` et `ENTRA_CLIENT_SECRET` comme **Masquées** pour éviter qu'elles n'apparaissent dans les journaux CI/CD.

### 3.3 Choisir votre architecture et définir le fichier de pipeline

GitLab utilise par défaut un seul `.gitlab-ci.yml` à la racine du dépôt. **Copiez le pipeline correspondant à l'architecture choisie :**

**Pour l'Option A (Container Apps) :**
```bash
cp infra/container-apps/.gitlab-ci.yml .gitlab-ci.yml
```

**Pour l'Option B (App Service) :**
```bash
cp infra/app-service/.gitlab-ci.yml .gitlab-ci.yml
```

> **Astuce :** Vous pouvez également configurer le chemin du fichier de configuration CI/CD dans **Paramètres → CI/CD → Pipelines généraux → Fichier de configuration CI/CD** pour pointer directement vers `infra/container-apps/.gitlab-ci.yml` ou `infra/app-service/.gitlab-ci.yml`.

---

## Étape 4 : Déployer

### Option A : Déployer via GitLab CI/CD (Recommandé)

Il suffit de pousser sur la branche `main` — le pipeline s'exécutera automatiquement :

```bash
git add .
git commit -m "Déployer l'infrastructure"
git push origin main
```

Le pipeline exécute 4 étapes :
1. **validate** — Vérifie la syntaxe Bicep et valide auprès d'Azure
2. **what-if** — Affiche les ressources qui seront créées/modifiées
3. **deploy** — Déploie l'infrastructure sur Azure
4. **build-push** — Construit votre image Docker et la déploie (si le Dockerfile/source a changé)

### Option B : Déployer manuellement (CLI local)

Si vous préférez déployer depuis votre machine locale :

```bash
# Se connecter
az login
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
RG_NAME="rg-myapp-prod"
LOCATION="canadacentral"

# ─── Pour Container Apps ───
az deployment group create \
  --resource-group $RG_NAME \
  --template-file infra/container-apps/main.bicep \
  --parameters @infra/container-apps/parameters.json \
  --parameters appName=myapp \
               entraClientId="<VOTRE_CLIENT_ID>" \
               entraClientSecret="<VOTRE_CLIENT_SECRET>" \
               entraTenantId="<VOTRE_TENANT_ID>" \
               location=$LOCATION

# ─── Pour App Service ───
az deployment group create \
  --resource-group $RG_NAME \
  --template-file infra/app-service/main.bicep \
  --parameters @infra/app-service/parameters.json \
  --parameters appName=myapp \
               entraClientId="<VOTRE_CLIENT_ID>" \
               entraClientSecret="<VOTRE_CLIENT_SECRET>" \
               entraTenantId="<VOTRE_TENANT_ID>" \
               location=$LOCATION
```

---

## Étape 5 : Post-déploiement — Mettre à jour l'URI de redirection

Après le déploiement, mettez à jour l'inscription d'application Entra ID avec l'URL réelle de l'application :

```bash
# Obtenir l'URL de l'application depuis les sorties du déploiement
# Container Apps :
APP_URL=$(az deployment group show --resource-group $RG_NAME --name main \
  --query properties.outputs.containerAppUrl.value -o tsv)

# App Service :
APP_URL=$(az deployment group show --resource-group $RG_NAME --name main \
  --query properties.outputs.webAppUrl.value -o tsv)

# Mettre à jour l'URI de redirection
az ad app update \
  --id <ENTRA_CLIENT_ID> \
  --web-redirect-uris "${APP_URL}/.auth/login/aad/callback"
```

---

## Étape 6 : Pousser votre image de conteneur

### Utilisation d'ACR Build (depuis GitLab ou localement)

```bash
# Obtenir le nom ACR depuis les sorties
ACR_NAME=$(az deployment group show --resource-group $RG_NAME --name main \
  --query properties.outputs.acrName.value -o tsv)

# Construire et pousser (ACR effectue la construction côté serveur — pas besoin de Docker local)
az acr build --registry $ACR_NAME --image myapp:v1 --file Dockerfile .

# Mettre à jour le conteneur (Container Apps)
az containerapp update \
  --name ca-myapp \
  --resource-group $RG_NAME \
  --image "${ACR_NAME}.azurecr.io/myapp:v1"

# Mettre à jour le conteneur (App Service)
az webapp config container set \
  --name <NOM_WEBAPP> \
  --resource-group $RG_NAME \
  --container-image-name "${ACR_NAME}.azurecr.io/myapp:v1"
```

---

## Ce qui est déployé

### Option A : Container Apps
| Ressource | Utilité |
|-----------|---------|
| **Identité managée affectée par l'utilisateur** | Authentification sans mot de passe vers ACR et Key Vault |
| **Azure Container Registry (Basic)** | Stocke les images Docker |
| **Espace de travail Log Analytics** | Journalisation centralisée |
| **Key Vault** | Gestion des secrets |
| **Environnement Container Apps** | Environnement d'hébergement géré |
| **Container App + Easy Auth** | Votre application avec SSO |

### Option B : App Service
| Ressource | Utilité |
|-----------|---------|
| **Identité managée affectée par l'utilisateur** | Authentification sans mot de passe vers ACR et Key Vault |
| **Azure Container Registry (Basic)** | Stocke les images Docker |
| **Espace de travail Log Analytics** | Journalisation centralisée |
| **Key Vault** | Gestion des secrets |
| **Plan App Service (Linux, B1)** | Calcul pour votre application |
| **App Service + Easy Auth** | Votre application avec SSO |
| **Paramètres de diagnostic** | Journaux vers Log Analytics |

---

## Flux SSO (Comment fonctionne Easy Auth)

```
Utilisateur → HTTPS → [Couche Easy Auth] → [Votre conteneur]
                            ↕
                   Microsoft Entra ID

1. L'utilisateur accède à l'URL de votre application
2. Easy Auth intercepte → redirige vers la connexion Entra ID
3. L'utilisateur s'authentifie avec Entra ID (SSO)
4. Entra ID renvoie un jeton d'authentification à Easy Auth
5. Easy Auth injecte les informations utilisateur en tant qu'en-têtes HTTP :
   - X-MS-CLIENT-PRINCIPAL        (revendications en base64)
   - X-MS-CLIENT-PRINCIPAL-ID     (ID d'objet utilisateur)
   - X-MS-CLIENT-PRINCIPAL-NAME   (email/UPN de l'utilisateur)
6. Votre conteneur reçoit la requête authentifiée
```

**Votre conteneur n'a PAS besoin de code d'authentification.** Lisez simplement les en-têtes si vous avez besoin des informations utilisateur.

---

## Personnalisation

### Modifier les ressources du conteneur (Container Apps)
Modifiez `parameters.json` :
```json
{
  "cpuCores": { "value": "1.0" },
  "memorySize": { "value": "2Gi" },
  "minReplicas": { "value": 1 },
  "maxReplicas": { "value": 5 }
}
```

### Modifier la taille du plan App Service
Modifiez `parameters.json` :
```json
{
  "appServicePlanSku": { "value": "S1" }
}
```

SKU disponibles : `B1`, `B2`, `B3`, `S1`, `S2`, `S3`, `P1v3`, `P2v3`, `P3v3`

### Restreindre le SSO à des utilisateurs/groupes spécifiques
Après le déploiement, allez dans **Inscription d'application Entra ID → Application d'entreprise** et activez **Affectation d'utilisateur requise**. Ensuite, attribuez des utilisateurs ou groupes spécifiques.

---

## Dépannage

| Problème | Solution |
|----------|----------|
| `403 Forbidden` après connexion | Vérifiez que l'URI de redirection correspond exactement à l'URL de votre application |
| `AADSTS50011: Reply URL mismatch` | Mettez à jour l'URI de redirection dans l'inscription d'application (Étape 5) |
| Le conteneur ne récupère pas depuis ACR | Vérifiez que l'identité managée a le rôle `AcrPull` sur l'ACR |
| Le pipeline échoue à `az login` | Vérifiez que les variables CI/CD GitLab sont correctes et non expirées |
| Easy Auth ne redirige pas | Assurez-vous que `platform.enabled = true` dans la configuration d'authentification |
| `401 Unauthorized` appels API | Ajoutez l'audience de votre API à `allowedAudiences` dans le fichier Bicep |

---

## Coûts mensuels estimés

### Container Apps (Plan Consommation)
| Composant | Coût |
|-----------|------|
| Niveau gratuit (180K sec-vCPU, 360K sec-Gio, 2M requêtes) | **0 $** |
| 1 vCPU + 2 Gio toujours actif | ~78 $/mois |
| ACR Basic | ~5 $/mois |
| Log Analytics (1 Go/jour) | ~2,76 $/mois |

### App Service
| Composant | Coût |
|-----------|------|
| Plan B1 (1 cœur, 1,75 Go) | ~13 $/mois |
| Plan S1 (1 cœur, 1,75 Go) | ~69 $/mois |
| ACR Basic | ~5 $/mois |
| Log Analytics (1 Go/jour) | ~2,76 $/mois |

> Utilisez le [Calculateur de prix Azure](https://azure.microsoft.com/fr-fr/pricing/calculator/) pour des estimations précises.

---

## Liens utiles

- [Documentation Azure Container Apps](https://learn.microsoft.com/fr-fr/azure/container-apps/)
- [Documentation App Service pour les conteneurs](https://learn.microsoft.com/fr-fr/azure/app-service/quickstart-custom-container)
- [Documentation Easy Auth](https://learn.microsoft.com/fr-fr/azure/container-apps/authentication)
- [Référence du langage Bicep](https://learn.microsoft.com/fr-fr/azure/azure-resource-manager/bicep/)
- [GitLab CI/CD avec Azure](https://docs.gitlab.com/ee/ci/cloud_deployment/index.html)
- [Calculateur de prix Azure](https://azure.microsoft.com/fr-fr/pricing/calculator/)
