"""
Azure Container + SSO Architecture Diagrams
Generates 3 diagrams for the meeting with Baktash:
  1. Azure Container Apps with Easy Auth SSO (Recommended)
  2. Azure App Service for Containers with SSO (Simpler Alternative)
  3. Azure Kubernetes Service with SSO (Overkill for this use case)
"""

from diagrams import Diagram, Cluster, Edge
from diagrams.azure.compute import ContainerApps, AppServices, KubernetesServices, ContainerRegistries
from diagrams.azure.identity import ActiveDirectory, ManagedIdentities
from diagrams.azure.network import ApplicationGateway, LoadBalancers, FrontDoors
from diagrams.azure.security import KeyVaults
from diagrams.azure.monitor import Monitor
from diagrams.azure.storage import BlobStorage
from diagrams.azure.devops import Repos
from diagrams.azure.general import Resourcegroups
from diagrams.onprem.client import Users, Client
from diagrams.generic.network import Firewall

graph_attr = {
    "fontsize": "14",
    "bgcolor": "white",
    "pad": "0.5",
    "nodesep": "0.8",
    "ranksep": "1.0",
}

# ──────────────────────────────────────────────
# DIAGRAM 1: Azure Container Apps + Easy Auth
# ──────────────────────────────────────────────
with Diagram(
    "Option A - Azure Container Apps with Easy Auth SSO",
    filename="C:/copilot/HEC/diagram_container_apps",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    outformat="png",
):
    users = Users("End Users\n(Browser)")

    with Cluster("Microsoft Entra ID\n(Azure AD)"):
        entra = ActiveDirectory("Identity\nProvider")

    with Cluster("Azure Subscription"):
        acr = ContainerRegistries("Azure Container\nRegistry (ACR)")

        with Cluster("Container Apps Environment"):
            with Cluster("Ingress + Easy Auth\n(SSO upstream)"):
                auth = Firewall("Built-in Auth\n(Easy Auth)")

            with Cluster("Container App"):
                app = ContainerApps("Your\nContainer")

        with Cluster("Supporting Services"):
            keyvault = KeyVaults("Key Vault\n(Secrets)")
            monitor = Monitor("Monitor &\nLog Analytics")
            identity = ManagedIdentities("Managed\nIdentity")

    users >> Edge(label="1. HTTPS request") >> auth
    auth >> Edge(label="2. Redirect to login", style="dashed") >> entra
    entra >> Edge(label="3. Auth token", style="dashed") >> auth
    auth >> Edge(label="4. Forward + headers\n(X-MS-CLIENT-PRINCIPAL)", color="green") >> app
    acr >> Edge(label="Pull image", style="dotted") >> app
    app >> Edge(style="dotted") >> keyvault
    app >> Edge(style="dotted") >> monitor
    app >> Edge(style="dotted") >> identity


# ──────────────────────────────────────────────
# DIAGRAM 2: Azure App Service for Containers
# ──────────────────────────────────────────────
with Diagram(
    "Option B - Azure App Service for Containers with SSO",
    filename="C:/copilot/HEC/diagram_app_service",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    outformat="png",
):
    users2 = Users("End Users\n(Browser)")

    with Cluster("Microsoft Entra ID\n(Azure AD)"):
        entra2 = ActiveDirectory("Identity\nProvider")

    with Cluster("Azure Subscription"):
        acr2 = ContainerRegistries("Azure Container\nRegistry (ACR)")

        with Cluster("App Service Plan"):
            with Cluster("Built-in Authentication\n(Easy Auth - SSO upstream)"):
                auth2 = Firewall("Easy Auth\nModule")
            app2 = AppServices("App Service\n(Your Container)")

        with Cluster("Supporting Services"):
            keyvault2 = KeyVaults("Key Vault\n(Secrets)")
            monitor2 = Monitor("Monitor &\nLog Analytics")
            identity2 = ManagedIdentities("Managed\nIdentity")

    users2 >> Edge(label="1. HTTPS request") >> auth2
    auth2 >> Edge(label="2. Redirect to login", style="dashed") >> entra2
    entra2 >> Edge(label="3. Auth token", style="dashed") >> auth2
    auth2 >> Edge(label="4. Forward\nauthenticated", color="green") >> app2
    acr2 >> Edge(label="Pull image", style="dotted") >> app2
    app2 >> Edge(style="dotted") >> keyvault2
    app2 >> Edge(style="dotted") >> monitor2
    app2 >> Edge(style="dotted") >> identity2


# ──────────────────────────────────────────────
# DIAGRAM 3: Azure Kubernetes Service (AKS)
# ──────────────────────────────────────────────
with Diagram(
    "Option C - Azure Kubernetes Service (AKS) with SSO",
    filename="C:/copilot/HEC/diagram_aks",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    outformat="png",
):
    users3 = Users("End Users\n(Browser)")

    with Cluster("Microsoft Entra ID\n(Azure AD)"):
        entra3 = ActiveDirectory("Identity\nProvider")

    with Cluster("Azure Subscription"):
        acr3 = ContainerRegistries("Azure Container\nRegistry (ACR)")

        with Cluster("AKS Cluster"):
            ingress = LoadBalancers("Ingress Controller\n(NGINX / Traefik)")

            with Cluster("Auth Middleware\n(oauth2-proxy / custom)"):
                auth3 = Firewall("OIDC Auth\nProxy")

            with Cluster("Pod"):
                app3 = KubernetesServices("Your\nContainer")

        with Cluster("Supporting Services"):
            keyvault3 = KeyVaults("Key Vault\n(Secrets)")
            monitor3 = Monitor("Monitor &\nLog Analytics")
            identity3 = ManagedIdentities("Managed\nIdentity")

    users3 >> Edge(label="1. HTTPS request") >> ingress
    ingress >> Edge(label="2. Route to auth") >> auth3
    auth3 >> Edge(label="3. OIDC redirect", style="dashed") >> entra3
    entra3 >> Edge(label="4. Auth token", style="dashed") >> auth3
    auth3 >> Edge(label="5. Forward\nauthenticated", color="green") >> app3
    acr3 >> Edge(label="Pull image", style="dotted") >> app3
    app3 >> Edge(style="dotted") >> keyvault3
    app3 >> Edge(style="dotted") >> monitor3
    app3 >> Edge(style="dotted") >> identity3


print("✅ All 3 diagrams generated successfully in C:\\copilot\\HEC\\")
print("   - diagram_container_apps.png  (Option A - Recommended)")
print("   - diagram_app_service.png     (Option B - Simpler)")
print("   - diagram_aks.png             (Option C - Overkill)")
