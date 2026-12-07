<!--
SPDX-FileCopyrightText: 2025 Intel Corporation

SPDX-License-Identifier: Apache-2.0
-->

# .github
This repository contains the GitHub Actions (workflows) used by the SD-Core
repositories.

## Using the reusable workflows

Call a workflow from a job, pin it to a commit SHA, and grant the job the
permissions listed in the table below:

```yaml
jobs:
  unit-tests:
    permissions:
      contents: read
    uses: omec-project/.github/.github/workflows/unit-test.yml@<commit-sha> # vX.Y.Z
    with:
      branch_name: ${{ github.ref }}
      test_flags: "-race -v"
```

- A called workflow can only use the permissions its caller grants. If the
  caller grants less than the "Caller must grant" column, the run fails to
  start.
- Pass secrets explicitly rather than with `secrets: inherit`, so each
  workflow only receives what it uses. See
  [`push.yml`](.github/workflows/push.yml) for an example.
- Every input is described in the `on.workflow_call` block of its workflow
  file. Most workflows accept `branch_name` (the ref to check out); the
  heavier ones also accept `timeout_minutes`.
- To cancel superseded pull request runs, set `concurrency` in the calling
  workflow, not in the reusable one.

## Workflows

| Workflow | Purpose | Required inputs | Secrets | Caller must grant |
| --- | --- | --- | --- | --- |
| [`build.yml`](.github/workflows/build.yml) | `go build ./...` | | | `contents: read` |
| [`check-clang-format.yml`](.github/workflows/check-clang-format.yml) | Check C/C++/Protobuf formatting | | | `contents: read` |
| [`check-spelling.yml`](.github/workflows/check-spelling.yml) | Spell-check Markdown using `.spellcheck.yml` | | | `contents: read` |
| [`docker-build.yml`](.github/workflows/docker-build.yml) | Build Docker images with `make docker-build` | | | `contents: read` |
| [`e2e-test.yml`](.github/workflows/e2e-test.yml) | Deploy the 5G core with Aether OnRamp and run gNBSim; with `chart_path`, deploy the caller's local sd-core chart | | | `contents: read` |
| [`fossa-scan.yml`](.github/workflows/fossa-scan.yml) | FOSSA license scan | | | `contents: read` |
| [`grype-scan.yml`](.github/workflows/grype-scan.yml) | Scan an SBOM for vulnerabilities; upload SARIF to Code Scanning | `changed`, `artifact_name` | | `contents: read`, `actions: read`, `security-events: write` |
| [`hadolint.yml`](.github/workflows/hadolint.yml) | Lint a Dockerfile | | | `contents: read` |
| [`license-check.yml`](.github/workflows/license-check.yml) | REUSE license compliance | | | `contents: read` |
| [`lint-charts.yml`](.github/workflows/lint-charts.yml) | `helm lint` every top-level chart | | | `contents: read` |
| [`lint.yml`](.github/workflows/lint.yml) | golangci-lint | | | `contents: read` |
| [`make-target-reuse.yml`](.github/workflows/make-target-reuse.yml) | Run one or more `make` targets with Python set up | | | `contents: read` |
| [`pre-commit-autoupdate.yml`](.github/workflows/pre-commit-autoupdate.yml) | Open a PR updating `.pre-commit-config.yaml` hooks to newer versions | | `GH_OMEC_PAT` | `contents: read` |
| [`publish-docs.yml`](.github/workflows/publish-docs.yml) | Build docs with `make multiversion` and deploy to GitHub Pages | | | `contents: read`, `pages: write`, `id-token: write` |
| [`release-image.yml`](.github/workflows/release-image.yml) | Build release images once; push to Docker Hub and GHCR | `version`, `changed` | `DOCKERHUB_USERNAME`, `DOCKERHUB_PASSWORD` | `contents: read`, `packages: write` |
| [`sbom-source.yml`](.github/workflows/sbom-source.yml) | Generate a source SBOM with Syft | `changed` | | `contents: read` |
| [`scorecard-analysis.yml`](.github/workflows/scorecard-analysis.yml) | OpenSSF Scorecard | | | read access to all scopes, `id-token: write`, `security-events: write` |
| [`stale-issue.yml`](.github/workflows/stale-issue.yml) | Mark and close stale issues and PRs | | | `actions: write`, `issues: write`, `pull-requests: write` |
| [`static-analysis.yml`](.github/workflows/static-analysis.yml) | staticcheck | | | `contents: read` |
| [`tag-github.yml`](.github/workflows/tag-github.yml) | Create a GitHub release when `VERSION` changes to `X.Y.Z` | | `GH_OMEC_PAT` | `contents: read` |
| [`unit-test.yml`](.github/workflows/unit-test.yml) | `go test` | | | `contents: read` |
| [`update-version.yml`](.github/workflows/update-version.yml) | Open a PR bumping `VERSION` to the next `-dev` version | `version`, `changed` | `GH_OMEC_PAT` | `contents: read` |
| [`upf-release-image.yml`](.github/workflows/upf-release-image.yml) | UPF release images for each CPU target | `version`, `changed` | `DOCKERHUB_USERNAME`, `DOCKERHUB_PASSWORD` | `contents: read`, `packages: write` |
| [`upf-route-control-tests.yml`](.github/workflows/upf-route-control-tests.yml) | UPF route-control unit tests | | | `contents: read` |
| [`validate.yml`](.github/workflows/validate.yml) | Build docs with `make html` | | | `contents: read` |
| [`webconsole-build-ui.yml`](.github/workflows/webconsole-build-ui.yml) | Build the webconsole UI | | | `contents: read` |

`publish-docs.yml`, `scorecard-analysis.yml`, `stale-issue.yml` and
`tag-github.yml` only run when the repository belongs to `allowed_org`
(default `omec-project`).

## Development

Workflow changes are checked by [actionlint](https://github.com/rhysd/actionlint)
and [zizmor](https://docs.zizmor.sh) in CI. Run the same checks locally with
`pre-commit run --all-files`. actionlint exceptions live in
[`.github/actionlint.yaml`](.github/actionlint.yaml); zizmor exceptions are
inline `# zizmor: ignore[...]` comments next to the affected lines.

## Reach out to us through

1. #sdcore-dev channel in [Aether Community Slack](https://aether5g-project.slack.com)
2. Raise Github [issues](https://github.com/omec-project/.github/issues/new)
