@description('Target environment: dev or prod')
@allowed(['dev', 'prod'])
param environment string

@description('Azure region for all resources')
param location string = resourceGroup().location

@description('SQL Server admin login (SQL auth, used for dacpac deployment only)')
param sqlAdminLogin string

@description('SQL Server admin password')
@secure()
param sqlAdminPassword string

@description('Entra ID tenant ID')
param entraClientId string

@description('Entra ID client secret')
@secure()
param entraClientSecret string

@description('Entra ID tenant ID')
param entraTenantId string

// ---------------------------------------------------------------------------
// Derived names
// ---------------------------------------------------------------------------

var appName = 'passport-${environment}'
var sqlServerName = 'passport-sql-${environment}'
var dbName = 'passport-${environment}'
var storageAccountName = 'passportstor${environment}'
var blobContainer = 'stamps-${environment}'
var identityName = 'passport-identity-${environment}'
var appServicePlanName = 'passport-plan-${environment}'

// ---------------------------------------------------------------------------
// User-assigned managed identity (11.3)
// ---------------------------------------------------------------------------

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: identityName
  location: location
}

// ---------------------------------------------------------------------------
// Azure SQL Server + Database
// ---------------------------------------------------------------------------

resource sqlServer 'Microsoft.Sql/servers@2023-05-01-preview' = {
  name: sqlServerName
  location: location
  properties: {
    administratorLogin: sqlAdminLogin
    administratorLoginPassword: sqlAdminPassword
    // Allow managed identity (AAD) auth alongside SQL auth so dacpac deploy works
    // and the web app uses MSI at runtime
    minimalTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
  }
}

// Allow Azure-internal services (App Service outbound IPs are Azure IPs)
resource sqlFirewallAzure 'Microsoft.Sql/servers/firewallRules@2023-05-01-preview' = {
  parent: sqlServer
  name: 'AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource sqlDatabase 'Microsoft.Sql/servers/databases@2023-05-01-preview' = {
  parent: sqlServer
  name: dbName
  location: location
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
  properties: {
    collation: 'SQL_Latin1_General_CP1_CI_AS'
  }
}

// ---------------------------------------------------------------------------
// Azure Blob Storage
// ---------------------------------------------------------------------------

resource storageAccount 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: storageAccountName
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-01-01' = {
  parent: storageAccount
  name: 'default'
}

resource stampsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-01-01' = {
  parent: blobService
  name: blobContainer
  properties: {
    publicAccess: 'None'
  }
}

// Grant managed identity Storage Blob Data Contributor on the storage account
var storageBlobDataContributorRoleId = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'

resource storageRoleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storageAccount.id, identity.id, storageBlobDataContributorRoleId)
  scope: storageAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageBlobDataContributorRoleId)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// ---------------------------------------------------------------------------
// App Service Plan (B1 Linux)
// ---------------------------------------------------------------------------

resource appServicePlan 'Microsoft.Web/serverfarms@2023-01-01' = {
  name: appServicePlanName
  location: location
  sku: {
    name: 'B1'
    tier: 'Basic'
  }
  kind: 'linux'
  properties: {
    reserved: true
  }
}

// ---------------------------------------------------------------------------
// Web App (11.1, 11.3, 11.4)
// ---------------------------------------------------------------------------

resource webApp 'Microsoft.Web/sites@2023-01-01' = {
  name: appName
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  properties: {
    serverFarmId: appServicePlan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'PYTHON|3.12'
      appCommandFile: 'uvicorn app.main:app --host 0.0.0.0 --port 8000'
      appSettings: [
        // DB — managed identity at runtime (no password)
        {
          name: 'DB_SERVER'
          value: '${sqlServer.properties.fullyQualifiedDomainName}'
        }
        {
          name: 'DB_NAME'
          value: dbName
        }
        {
          name: 'AZURE_CLIENT_ID'
          value: identity.properties.clientId
        }
        // Blob storage — connection string (key-based; identity role grant above)
        {
          name: 'AZURE_STORAGE_CONNECTION_STRING'
          value: 'DefaultEndpointsProtocol=https;AccountName=${storageAccount.name};AccountKey=${storageAccount.listKeys().keys[0].value};EndpointSuffix=core.windows.net'
        }
        {
          name: 'BLOB_CONTAINER'
          value: blobContainer
        }
        // Entra ID app registration
        {
          name: 'ENTRA_TENANT_ID'
          value: entraTenantId
        }
        {
          name: 'ENTRA_CLIENT_ID'
          value: entraClientId
        }
        {
          name: 'ENTRA_CLIENT_SECRET'
          value: entraClientSecret
        }
        // Misc
        {
          name: 'SCM_DO_BUILD_DURING_DEPLOYMENT'
          value: 'true'
        }
      ]
    }
  }
}

// ---------------------------------------------------------------------------
// Outputs (11.3 — identity principal ID for manual SQL role grant)
// ---------------------------------------------------------------------------

@description('Managed identity principal ID — use this to grant db_datareader/db_datawriter in Azure SQL via AAD.')
output identityPrincipalId string = identity.properties.principalId

@description('Managed identity client ID — already set as AZURE_CLIENT_ID app setting.')
output identityClientId string = identity.properties.clientId

@description('Web App default hostname')
output webAppHostname string = webApp.properties.defaultHostName

@description('SQL Server FQDN')
output sqlServerFqdn string = sqlServer.properties.fullyQualifiedDomainName
