# KnowledgeMesh Helm Chart

Install:

```powershell
helm upgrade --install knowledgemesh deploy/helm/knowledgemesh --namespace knowledgemesh --create-namespace
```

Override production values in a separate file:

```powershell
helm upgrade --install knowledgemesh deploy/helm/knowledgemesh `
  --namespace knowledgemesh `
  --create-namespace `
  -f deploy/helm/knowledgemesh/values.yaml `
  -f values.prod.yaml
```

Set real image repositories, hosts, TLS secret, storage class, and secret values before deploying.
