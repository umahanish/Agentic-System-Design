# Pipelines (step 13)

Three GitHub Actions pipelines. They live here, not in `.github/workflows/`, so they do not run until
you copy them into your fork and set it up ([step 13](../blueprint/13-pipelines.md)).

| File | Starts on | Ends with |
|---|---|---|
| `iac.yml` | A pull request or push touching `terraform/` | A reviewed `terraform apply` in the protected environment |
| `mlops.yml` | A manual run | A pull request that promotes a new model digest to staging |
| `app-deploy.yml` | A push touching `implementations/` | A pull request that pins the new agent image digest in the overlays |

Before you use them: delete the clouds you do not use, set the repository variables from the bootstrap
outputs, and pin every third-party action to a full commit SHA.
