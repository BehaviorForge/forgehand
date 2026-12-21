# GitHub review gate

[Review](../.github/workflows/review.yml) runs for non-draft pull requests into main. A new head cancels the previous run. Every change needs an issue, a PR and a passing `ForgeHand / verified` status on its exact head.

- An owner-authored PR from the same repository runs automatically in `owner-ci` when the owner triggered the event. Identity uses the numeric GitHub ID 8361624. A different sender still triggers the protected gate.
- For other PRs, inspect the diff, approve the current head in GitHub and then approve the `code-review` environment deployment. The report job checks the owner's latest substantive review against that SHA. If the review came late, rerun the failed report job. Fork runs may need an additional Actions approval.

## Repository settings

- Protect main including administrators. Require PRs, resolved conversations and the GitHub Actions status above. The blanket approval count is zero because the trusted workflow checks reviews conditionally. Block force pushes and deletion.
- Allow local actions only, restrict the default token to read, disable approving pull requests and require workflow approval for all external contributors. Keep repository and organization secrets, write access and self-hosted runners away from contributors. Same-repository writers can add workflows on other branches. Give untrusted contributors fork access only.
- Create both environments before accepting PRs. Restrict both to protected branches. Configure code-review with the owner as required reviewer, prevent self-review and disable administrator bypass. Leave owner-ci without required reviewers. Neither environment should contain secrets. A missing environment can be auto-created without protection.

## Trust boundary

The workflow uses pull_request_target so a PR cannot replace its own gate. This event normally has privileged context. The test job has empty permissions. A separate fresh report runner can read PR reviews and publish commit statuses. It never checks out code or reads test artifacts. Never check out a candidate on the host, interpolate PR text into shell scripts, restore caches, consume PR artifacts, use deployment credentials or add publishing steps here. Only the base commit's ci directory is checked out. The Docker image is built from its trusted Dockerfile. The runner fetches the public PR ref without credentials, compares the full SHA and streams an archive into a disposable container. The build, installation and tests run without networking, CI variables, host mounts or a Docker socket. Logs and results are untrusted. Container isolation reduces risk but is not a VM boundary.

## Validation

Test a fork and an internal PR with harmless changes. Confirm that owner branches run automatically, other tests wait for approval, the initiator cannot approve, a new push requires fresh review, stale heads fail and a current reviewed head passes. Never add a real secret to a test fixture.

[GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [Event security](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request_target) · [Fork approval settings](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/approve-runs-from-forks)
