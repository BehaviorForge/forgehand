# GitHub review gate

[PR tests](../.github/workflows/review.yml) queues checks for non-draft pull requests into main. A new head cancels the previous run. Every change needs an issue, a PR and a passing `ForgeHand / verified` status on its exact head.

- An owner-authored PR from the same repository runs automatically in `owner-ci` when the owner triggered the event. Identity uses the numeric GitHub ID 8361624. A different sender still triggers the protected gate.
- All other PRs wait for the owner in `code-review` before a runner starts. This includes forks and same-repository contributions from other authors. Rejecting admission skips the report job too.

## Approve a contribution

1. Inspect **Files changed** and compare the latest commit with the SHA in the run title. Check packaging, workflows, scripts and tests. Leave the run waiting or reject it if unsure.
2. To authorize execution, open **Actions → PR tests** and select that run. Choose **Review deployments → code-review → Approve and deploy**. This only permits isolated CI. It publishes no builds. If GitHub also asks for fork workflow approval, review the workflow before granting it.
3. To authorize merging, submit an approving PR review on that same commit. You can do this before allowing CI. If the report already failed for a missing review, rerun only the report job after reviewing. The required test and verified status still apply.
4. A new push needs fresh approval. Never approve a stale run. If a branch policy rejects the deployment before review, check the environment configuration below.

## Critical files

GitHub uses [CODEOWNERS](../.github/CODEOWNERS) from the base branch to request review from `@dev3loperb` for changes to the policy, CI, packaging and container tooling. A PR that edits the policy is still evaluated against the current version on `main`.

Enable **Require review from Code Owners** in the classic protection rule for `main`. Keep `dev3loperb` as the sole exception under **Allow specified actors to bypass required pull requests**. GitHub applies this exception to the person merging. The separate ruleset must still require the PR and checks for everyone. The report job independently requires the owner's review for external heads.

## Repository settings

- Protect main including administrators. Require PRs, resolved conversations and the GitHub Actions status above. Branch protection requires one current review and approval of the last push. Only dev3loperb may bypass that review. A separate ruleset with no bypass requires a PR, the test job and the verified status even for the owner. The workflow checks approval on external contributions because a branch exception applies to the merger. Block force pushes and deletion.
- Limit the pull_request_target event policy to .github/workflows/review.yml. Allow local actions only, restrict the default token to read, disable approving pull requests and require workflow approval for all external contributors. Keep repository and organization secrets, write access and self-hosted runners away from contributors. Same-repository writers can add workflows on other branches. Give untrusted contributors fork access only.
- Create both environments before accepting PRs. For `code-review`, choose **Selected branches and tags** with exactly one branch rule, `main`. The pull_request_target workflow uses the trusted base branch. Never add contributor branches or wildcard patterns. Restrict `owner-ci` to protected branches. Configure code-review with the owner as required reviewer, and prevent self-review. Administrators can explicitly bypass environment approval for `code-review`. This does not satisfy the external PR review check. Leave owner-ci without required reviewers. Neither environment should contain secrets. A missing environment can be auto-created without protection.

## Trust boundary

The workflow uses pull_request_target so a PR cannot replace its own gate. This event normally has privileged context. The test job has empty permissions. A separate fresh report runner can read PR reviews and publish commit statuses. It never checks out code or reads test artifacts. Never check out a candidate on the host, interpolate PR text into shell scripts, restore caches, consume PR artifacts, use deployment credentials or add publishing steps here. Only the base commit's ci directory is checked out. The Docker image is built from its trusted Dockerfile. The runner fetches the public PR ref without credentials, compares the full SHA and streams an archive into a disposable container. The build, installation and tests run without networking, CI variables, host mounts or a Docker socket. Logs and results are untrusted. Container isolation reduces risk but is not a VM boundary.

## Validation

Test a fork and an internal PR with harmless changes. Confirm that owner branches run automatically, other tests wait for approval, the initiator cannot approve, a new push requires fresh review, stale heads fail and a current reviewed head passes. Never add a real secret to a test fixture.

[GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [Event security](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request_target) · [Fork approval settings](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/approve-runs-from-forks)

## Controller tests

Run `python3 -I -m unittest discover -s tests -p test_review.py` from the checkout. The controller takes a decimal PR number and a reviewed full SHA. It needs Git and the prebuilt review image. Only the trusted base driver is passed to the container as shell code. Candidate files travel through stdin as a tar archive. A controller change takes effect on the next PR after merging, so validate the proposed controller in a disposable local workspace too.
