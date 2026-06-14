# Passport Infrastructure

Bicep template that provisions all Azure resources for a given environment.

## Resources created

| Resource | Dev name | Prod name |
|---|---|---|
| App Service Plan (B1 Linux) | `passport-plan-dev` | `passport-plan-prod` |
| Web App (Python 3.12) | `passport-dev` | `passport-prod` |
| Azure SQL Server | `passport-sql-dev` | `passport-sql-prod` |
| Azure SQL Database | `passport-dev` | `passport-prod` |
| Storage Account | `passportstordev` | `passportstorprod` |
| Blob Container | `stamps-dev` | `stamps-prod` |
| User-assigned Managed Identity | `passport-identity-dev` | `passport-identity-prod` |

## Prerequisites

- Azure CLI installed and logged in (`az login`)
- A resource group already created per environment
- The Entra ID app registration already exists (client ID + secret ready)

## Deploy

```bash
# Dev
az deployment group create \
  --resource-group passport-dev-rg \
  --template-file infra/main.bicep \
  --parameters infra/parameters/dev.bicepparam \
  --parameters sqlAdminPassword='<password>' \
               entraClientId='<client-id>' \
               entraClientSecret='<secret>' \
               entraTenantId='<tenant-id>'

# Prod
az deployment group create \
  --resource-group passport-prod-rg \
  --template-file infra/main.bicep \
  --parameters infra/parameters/prod.bicepparam \
  --parameters sqlAdminPassword='<password>' \
               entraClientId='<client-id>' \
               entraClientSecret='<secret>' \
               entraTenantId='<tenant-id>'
```

## One-time SQL role grant (manual — cannot be automated in Bicep)

After deployment, the managed identity's principal ID is in the deployment output (`identityPrincipalId`). Connect to the Azure SQL database as an AAD admin and run:

```sql
-- Replace <display-name> with the identity resource name (e.g. passport-identity-dev)
-- Replace <principal-id> with the output value from the deployment
CREATE USER [<display-name>] FROM EXTERNAL PROVIDER;
ALTER ROLE db_datareader ADD MEMBER [<display-name>];
ALTER ROLE db_datawriter ADD MEMBER [<display-name>];
```

The web app authenticates to SQL via managed identity at runtime (`Authentication=ActiveDirectoryMsi` in the pyodbc connection string). SQL admin credentials are used only for dacpac deployments from CI/CD.

## Schema deployment (dacpac)

Run after infrastructure is provisioned (or whenever schema changes):

```bash
# Dev
dotnet build db/
dotnet publish db/ --configuration Release

# Then deploy via VS Code MSSQL extension or sqlpackage CLI:
sqlpackage /Action:Publish \
  /SourceFile:db/bin/Debug/Passport.dacpac \
  /Profile:db/dev.publish.xml \
  /TargetPassword:<sql-admin-password>
```

## App deployment

After CI/CD is configured (Phase 12), deployment is automatic. For manual deployment:

```bash
# Build frontend
cd frontend && npm run build && cd ..

# Package and deploy
cd backend
zip -r ../deploy.zip . --exclude "*.pyc" --exclude ".venv/*"
az webapp deploy \
  --resource-group passport-dev-rg \
  --name passport-dev \
  --src-path ../deploy.zip \
  --type zip
```

## Storage account note

The storage account connection string is set as an app setting by Bicep. The managed identity is also granted `Storage Blob Data Contributor` on the storage account via role assignment in the template. Either auth method works; the app currently uses the connection string (env var `AZURE_STORAGE_CONNECTION_STRING`).
