# Préparation de réunion : Azure Container App + Architecture SSO
**Organisateur :** Baktash | **Format :** Microsoft Teams | **Durée :** 2–3 heures de consultation

---

## Objectifs de la réunion (Résumé de l'ordre du jour)

1. **Valider l'architecture** (Azure Container Apps) ou proposer des alternatives
2. **Comprendre l'écosystème de conteneurs Azure** et les composants statiques
3. **Test PoC** de l'architecture incluant le SSO (hors production)
4. **Rôles et gestion des accès** pour la modification des conteneurs
5. **Compréhension des coûts**

---

## 1. Validation de l'architecture : Azure Container Apps vs Alternatives

### Diagrammes d'architecture

#### Option A : Azure Container Apps avec SSO Easy Auth
![Option A — Azure Container Apps avec SSO Easy Auth](diagram_container_apps.png)

#### Option B : Azure App Service pour les conteneurs avec SSO
![Option B — Azure App Service pour les conteneurs avec SSO](diagram_app_service.png)

---

### Option A : Azure Container Apps (ACA) ✅ Bon choix
- Plateforme de conteneurs **entièrement gérée**, serverless (abstrait Kubernetes)
- **« Easy Auth »** intégré prenant en charge le SSO avec Microsoft Entra ID (Azure AD), GitHub, Google, OpenID Connect
- Le SSO se situe **au niveau de la couche d'entrée (ingress)** (en amont, pas à l'intérieur du conteneur) — correspond à votre exigence
- Capacité de mise à l'échelle à zéro (économies de coûts au repos)
- Mise à l'échelle pilotée par les événements

### Option B : Azure App Service (pour les conteneurs) ✅ Alternative plus simple
- **Intégration SSO la plus facile** de toutes les options — intégrée, clé en main
- PaaS entièrement géré, aucune connaissance Kubernetes requise
- Idéal pour un **conteneur web unique** avec des besoins SSO simples
- Emplacements de préproduction, domaines personnalisés, SSL intégrés
- ⚠️ Moins flexible pour les charges de travail non-HTTP ou pilotées par les événements

### Option C : Azure Kubernetes Service (AKS) ⚠️ Probablement surdimensionné
- API Kubernetes complète — flexibilité maximale
- Le SSO nécessite une **configuration manuelle** (NGINX Ingress + OIDC, ou API Management)
- **Surcoût opérationnel élevé** pour un scénario à conteneur unique
- Idéal pour les architectures multi-services complexes

### 💡 Recommandation à discuter avec le CSA
| Critère                | App Service     | Container Apps  | AKS            |
|------------------------|-----------------|-----------------|----------------|
| Facilité SSO           | ⭐⭐⭐ Plus facile| ⭐⭐ Bien        | ⭐ Manuel       |
| Charge de gestion      | ⭐⭐⭐ Plus faible| ⭐⭐ Faible      | ⭐ Élevée       |
| Flexibilité            | ⭐ Limitée      | ⭐⭐ Bonne       | ⭐⭐⭐ Complète  |
| Coût (conteneur unique)| ⭐⭐⭐ Plus bas   | ⭐⭐ Compétitif  | ⭐ Plus cher    |
| Mise à l'échelle à zéro| ❌ Non          | ✅ Oui          | ❌ Non (par défaut)|

**Question clé pour le CSA :** Étant donné un conteneur unique avec SSO en amont, Azure Container Apps est-il le bon choix, ou App Service pour les conteneurs serait-il plus simple et moins cher ?

---

## 2. Écosystème de conteneurs Azure — Composants clés

### Environnement Container Apps
- **Environnement géré :** Périmètre logique regroupant les Container Apps (VNet partagé, journalisation, Dapr)
- **Container App :** L'application réelle exécutant votre image de conteneur
- **Révisions :** Instantanés immuables d'une version de Container App (permet le déploiement blue/green)
- **Réplicas :** Instances d'une révision (mise à l'échelle horizontale)

### Composants d'infrastructure clés
| Composant                          | Rôle                                              |
|------------------------------------|---------------------------------------------------|
| **Azure Container Registry (ACR)** | Stocke vos images Docker/OCI                      |
| **Environnement Container Apps**   | Environnement d'hébergement (réseau, journalisation)|
| **Container App**                  | Votre application en cours d'exécution            |
| **Ingress**                        | Routage HTTP/TCP, terminaison HTTPS, Easy Auth    |
| **Identité managée**               | Authentification sans mot de passe vers les services Azure|
| **Azure Key Vault**                | Gestion des secrets                               |
| **Azure Monitor / Log Analytics**  | Journalisation et surveillance                    |

### Composants statiques (toujours présents)
- **Environnement** Container Apps (le cluster Kubernetes géré sous-jacent)
- **ACR** (stockage des images)
- **VNet** (si réseau personnalisé utilisé)
- **Espace de travail Log Analytics** (pour les journaux)

---

## 3. Architecture SSO — « Easy Auth » (Authentification intégrée)

### Fonctionnement (en amont, pas dans le conteneur)
```
Utilisateur → HTTPS → [Easy Auth / Couche Ingress] → [Votre conteneur]
                            ↕
                  Microsoft Entra ID (Azure AD)
                  ou autre fournisseur d'identité
```

**Le SSO est géré AVANT que la requête n'atteigne votre conteneur** — exactement ce que l'équipe souhaite.

### Étapes de configuration (pour le PoC)
1. Créer une **Container App** dans le portail Azure
2. Aller dans **Sécurité > Authentification**
3. Cliquer sur **Ajouter un fournisseur d'identité** → sélectionner **Microsoft Entra ID**
4. Azure crée automatiquement une inscription d'application (ou utiliser une existante)
5. Définir **« Exiger l'authentification »** pour les requêtes non authentifiées
6. Enregistrer → Le SSO est actif

### Ce que votre conteneur reçoit
- En-têtes HTTP injectés par Easy Auth :
  - `X-MS-CLIENT-PRINCIPAL` — Revendications utilisateur encodées en Base64
  - `X-MS-CLIENT-PRINCIPAL-ID` — ID d'objet utilisateur
  - `X-MS-CLIENT-PRINCIPAL-NAME` — Email/UPN de l'utilisateur
- **Aucun SDK ni modification de code nécessaire** dans le conteneur

### Questions à poser au CSA
- [ ] Pouvons-nous utiliser Easy Auth pour nos exigences spécifiques en matière de fournisseur d'identité ?
- [ ] Devons-nous restreindre l'accès à des groupes/rôles Entra ID spécifiques ?
- [ ] Devons-nous utiliser le flux dirigé par le serveur (redirection) ou le flux dirigé par le client (jeton) ?
- [ ] Avons-nous besoin de configurer le magasin de jetons (Azure Blob Storage pour la mise à l'échelle) ?

---

## 4. Rôles et gestion des accès (RBAC)

### Rôles intégrés pour Container Apps
| Rôle                            | Permissions                                            |
|---------------------------------|--------------------------------------------------------|
| **Container Apps Contributor**  | Gestion complète : créer, mettre à jour, supprimer, mettre à l'échelle |
| **Container Apps Operator**     | Tâches opérationnelles : mettre à l'échelle, redémarrer (pas de modification de configuration) |
| **Reader (Lecteur)**            | Accès en lecture seule aux ressources Container App    |

### Permissions RBAC clés (fournisseur Microsoft.App)
- `Microsoft.App/containerApps/read` — Afficher les Container Apps
- `Microsoft.App/containerApps/write` — Créer/mettre à jour les Container Apps
- `Microsoft.App/containerApps/delete` — Supprimer les Container Apps

### Pour qu'une personne puisse modifier/mettre à jour le conteneur :
1. Attribuer le rôle **Container Apps Contributor** au niveau du groupe de ressources ou de l'application
2. Accorder le rôle **AcrPush** sur l'ACR (pour pousser de nouvelles images)
3. Optionnellement, utiliser une **Identité managée** pour les déploiements via pipeline CI/CD

### Rôles personnalisés
Si les rôles intégrés sont trop larges, créer un rôle personnalisé avec uniquement les permissions nécessaires (par ex., autoriser `write` mais pas `delete`).

### Questions à poser au CSA
- [ ] Quelle est la configuration RBAC recommandée pour une petite équipe (dev + ops) ?
- [ ] Devons-nous utiliser une Identité managée pour les déploiements CI/CD ?
- [ ] Comment configurer les permissions ACR en parallèle des permissions Container Apps ?
- [ ] ABAC (Contrôle d'accès basé sur les attributs) pour l'accès au niveau du dépôt ACR ?

---

## 5. Estimation des coûts

### Plan Consommation (Paiement à l'utilisation) — Recommandé pour démarrer

**Allocations mensuelles gratuites (incluses chaque mois) :**
- 180 000 secondes de vCPU (~50 heures de 1 vCPU)
- 360 000 secondes de Gio (~100 heures de 1 Gio)
- 2 millions de requêtes HTTP

**Au-delà du niveau gratuit :**
| Ressource     | Tarif                              |
|---------------|------------------------------------|
| vCPU          | ~0,000024 $ / seconde de vCPU      |
| Mémoire       | ~0,0000025 $ / seconde de Gio      |
| Requêtes HTTP | 0,40 $ / million de requêtes       |

### Exemple : Un seul conteneur fonctionnant 24h/24 7j/7 (1 vCPU, 2 Gio de RAM, 10M requêtes/mois)
| Poste                | Coût mensuel |
|----------------------|-------------|
| vCPU                 | ~62 $       |
| Mémoire              | ~13 $       |
| Requêtes HTTP        | ~3,20 $     |
| **Total**            | **~78 $/mois (~940 $/an)** |

### Coûts supplémentaires à prendre en compte
- **Azure Container Registry (ACR) :** Niveau Basic ~5 $/mois, Standard ~20 $/mois
- **Log Analytics :** ~2,76 $/Go ingéré
- **Domaine personnalisé / SSL :** Inclus avec Container Apps
- **Intégration VNet :** Peut entraîner des coûts réseau supplémentaires

### Conseils pour réduire les coûts
- **Mise à l'échelle à zéro** si l'application n'est pas utilisée 24h/24 7j/7 (économies significatives)
- Utiliser le **plan Consommation** pour les charges de travail variables
- Le niveau gratuit couvre entièrement les usages légers

### Questions à poser au CSA
- [ ] Compte tenu de notre trafic prévu, plan Consommation ou plan Dédié ?
- [ ] Y a-t-il des coûts cachés (réseau, sortie de données, journalisation) ?
- [ ] Pouvons-nous configurer des alertes budgétaires et des plafonds de coûts ?

---

## Liste de vérification pré-réunion

### Informations à rassembler avant la réunion
- [ ] Quelle image de conteneur sera déployée ? (technologie, taille, ports)
- [ ] Quel fournisseur d'identité sera utilisé pour le SSO ? (Microsoft Entra ID, OIDC personnalisé ?)
- [ ] Volume de trafic attendu et schémas d'utilisation (24h/24 7j/7 ou heures ouvrables ?)
- [ ] Abonnement Azure et groupe de ressources existants ?
- [ ] Exigences de conformité ou de sécurité (isolation VNet, points de terminaison privés) ?
- [ ] Qui a besoin d'un accès pour modifier le conteneur ? (taille de l'équipe, rôles)
- [ ] Pipeline CI/CD prévu ? (GitHub Actions, Azure DevOps ?)

### Questions à apporter au CSA
1. Azure Container Apps est-il le bon service, ou App Service pour les conteneurs serait-il plus simple pour notre cas d'usage ?
2. Pouvez-vous nous guider à travers la configuration Easy Auth pour notre fournisseur d'identité spécifique ?
3. Quel est le diagramme d'architecture recommandé pour notre scénario ?
4. Quels rôles RBAC devrions-nous attribuer pour notre équipe ?
