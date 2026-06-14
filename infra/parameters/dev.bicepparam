using '../main.bicep'

param environment = 'dev'
param location = 'eastus'

// SQL admin — used only for dacpac deployment; web app authenticates via managed identity
param sqlAdminLogin = 'passportadmin'
@secure()
param sqlAdminPassword = ''     // supply via --parameters or Key Vault reference at deploy time

// Entra ID app registration (single registration, separate redirect URIs per env)
param entraClientId = ''        // supply at deploy time
@secure()
param entraClientSecret = ''    // supply at deploy time
param entraTenantId = ''        // supply at deploy time
