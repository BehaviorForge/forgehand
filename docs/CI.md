# GitHub review gate

[Review](../.github/workflows/review.yml) runs for non-draft pull requests into main, including same-repository branches and forks. A new head cancels the previous run. A pending job is expected. Review the diff, compare the full SHA in the run title with the PR and approve the **code-review** environment deployment. This approval is separate from approving a code review.

## Repository settings

- Require pull requests for main. Block force pushes and deletion. Dismiss stale reviews. Require resolution of review conversations.
- Under Actions, allow local actions only, restrict the default token to read, disable approving pull requests and require approval for all external contributors. Keep repository and organization secrets, write access and self-hosted runners away from contributors. Same-repository writers can add workflows on other branches. Give untrusted contributors fork access only.
- Create the code-review environment **before** enabling contributions. Allow protected branches only, require trusted reviewers and prevent self-review. Disable administrator bypass where available. Never put secrets in this environment. With a single reviewer, that person's own runs need an additional independent reviewer. A missing environment can be auto-created without rules. Check settings after migrations.
- Approvals cover the tested head only. Check the current SHA and result before merge. The workflow runs in the base context and does not post a required head status. Do not equate merge eligibility with a successful test.

## Trust boundary

The workflow uses pull_request_target so a PR cannot replace its own gate. This event normally has privileged context. Keep permissions empty. Never check out a candidate on the host, interpolate PR text into shell scripts, restore caches, consume PR artifacts, use deployment credentials or add publishing steps here. Only the base commit's ci directory is checked out. The Docker image is built from its trusted Dockerfile. The runner fetches the public PR ref without credentials, compares the full SHA and streams an archive into a disposable container. The build, installation and tests run without networking, CI variables, host mounts or a Docker socket. Logs and results are untrusted. Container isolation reduces risk but is not a VM boundary.

## Validation

Test a fork and an internal PR with harmless changes. Confirm that no test step starts before approval, the initiator cannot approve, a new push requires fresh review, stale heads fail and a current reviewed head passes. Keep a second authorized reviewer available for maintainer PRs. Never add a real secret to a test fixture.

[GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [Event security](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request_target) · [Fork approval settings](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/approve-runs-from-forks)

## Controller tests

Run `python3 -I -m unittest discover -s tests -p test_review.py` from the checkout. The controller takes a decimal PR number and a reviewed full SHA. It needs Git and the prebuilt review image. Only the trusted base driver is passed to the container as shell code. Candidate files travel through stdin as a tar archive. A controller change takes effect on the next PR after merging, so validate the proposed controller in a disposable local workspace too.
