using '../main.bicep'

param environment = 'prod'
param location = 'eastus'

param sqlAdminLogin = 'passportadmin'
@secure()
param sqlAdminPassword = ''     // supply via --parameters or Key Vault reference at deploy time

param entraClientId = ''        // supply at deploy time
@secure()
param entraClientSecret = ''    // supply at deploy time
param entraTenantId = ''        // supply at deploy time
