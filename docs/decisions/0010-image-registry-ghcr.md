# 0010: The backend image is in the GitHub Container Registry

- **Status:** accepted
- **Date:** 2026-12-15
- **Involved:** Konrad

## Context

So that K3s can start the backend, it needs a container image. That is a
ready-packed program with Python and all packages. It must be clear who builds
the image and where K3s gets it from.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: GitHub Actions builds, the GitHub Container Registry (ghcr.io) stores | Automatic at every push to `main`; lives with the code; free for public packages | Dependency on GitHub (see [Infrastructure and lock-in](../Infrastructure-and-Lock-in.md)); the package must be public or K3s needs credentials |
| B: Build in the VM and load with `k3s ctr images import` | No additional service | Manual work for every new version; not traceable which state is running |

## Decision

We take **option A**, because the image then always matches the state of
`main` and nobody has to build by hand.

## Consequences

- The workflow `.github/workflows/backend-image.yml` builds the image from
  `src/backend/Dockerfile` when something changes in `src/backend/`. On
  `main` it uploads it as `ghcr.io/gruppe-666/mowato-backend:latest` and with
  the commit ID; for pull requests it only builds.
- After the first run, someone with admin rights must set the package on
  GitHub to "public" once. Otherwise K3s needs an `imagePullSecret`.
- Moving away from GitHub would work with any other registry: only adapt the
  workflow and `image:` in `deploy/k3s/`.
