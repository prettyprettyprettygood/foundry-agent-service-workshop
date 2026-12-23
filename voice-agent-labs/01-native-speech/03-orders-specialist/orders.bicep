// Your orders MCP server, and the project connection a voice agent uses to call it.
// It joins the Container Apps environment that Setup created for the inventory server.
param labId string
param image string
param location string
param environmentId string
param registryServer string
param registryIdentityId string
param inventoryAppName string
param accountName string
param projectName string
param audience string

@description('Whether the internet can reach the server. Turn this on only after it asks for a sign-in.')
param public bool

resource inventory 'Microsoft.App/containerApps@2024-03-01' existing = {
  name: inventoryAppName

  resource signIn 'authConfigs' existing = {
    name: 'current'
  }
}

resource orders 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'mcp-orders-${labId}'
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${registryIdentityId}': {}
    }
  }
  properties: {
    managedEnvironmentId: environmentId
    configuration: {
      activeRevisionsMode: 'Single'
      registries: [
        { server: registryServer, identity: registryIdentityId }
      ]
      ingress: {
        external: public
        targetPort: 8080
        transport: 'http'
        allowInsecure: false
      }
    }
    template: {
      containers: [
        {
          name: 'orders'
          image: image
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            // The server checks this role itself, after Container Apps validates the token.
            { name: 'REQUIRED_ROLE', value: 'Inventory.Read' }
          ]
          probes: [
            {
              type: 'Startup'
              tcpSocket: { port: 8080 }
              initialDelaySeconds: 1
              periodSeconds: 5
              failureThreshold: 30
            }
            {
              type: 'Readiness'
              tcpSocket: { port: 8080 }
              periodSeconds: 5
              failureThreshold: 3
            }
          ]
        }
      ]
      // No replicas run, and you pay nothing for them, while nobody calls the server.
      scale: { minReplicas: 0, maxReplicas: 1 }
    }
  }

  // Accept the same callers as the inventory server: you, and your project's identity.
  resource signIn 'authConfigs' = {
    name: 'current'
    properties: {
      platform: { enabled: true }
      globalValidation: {
        unauthenticatedClientAction: 'Return401'
        excludedPaths: [
          '/health'
        ]
      }
      identityProviders: inventory::signIn.properties.identityProviders
    }
  }
}

resource account 'Microsoft.CognitiveServices/accounts@2025-09-01' existing = {
  name: accountName

  resource project 'projects' existing = {
    name: projectName
  }
}

// The connection holds the address and how to sign in, so the agent stores neither.
// A private server has a different address, so the connection waits for the public one.
resource connection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-09-01' = if (public) {
  parent: account::project
  name: 'orders-mcp-${labId}'
  properties: {
    category: 'RemoteTool'
    target: 'https://${orders.properties.configuration.ingress.fqdn}/mcp'
    #disable-next-line BCP036
    authType: 'ProjectManagedIdentity'
    #disable-next-line BCP037
    audience: audience
    isSharedToAll: true
  }
}

output url string = 'https://${orders.properties.configuration.ingress.fqdn}'
output connectionName string = public ? connection.name : ''
