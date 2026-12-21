# Review gate

The source repository accepts public GitHub PRs or GitLab MRs, including forks. Both use the same manual gate. The trusted controller is a separate GitLab project. There is no automatic PR execution or webhook. Approval means a maintainer reviewed the exact head and pressed the protected manual job. This does not query host review state.

## One-time setup

1. Disable GitHub Actions or GitLab CI in the contribution repository before accepting pushes. Never run fork pipelines in the parent. Do not put secrets or runners in this repository. A fork owner controls their own infrastructure.
2. In a separate maintainer-only GitLab project (18.1+), install reviewed copies of `.gitlab-ci.yml` and `ci/`. Set the public source URLs in `ci/review.sh` to the canonical repositories. BehaviorForge/forgehand is an assumed path. Update the controller only through separate trusted review. Do not mirror proposed CI changes automatically.
3. Protect the controller default branch. Block direct pushes. Disable pipeline variable overrides and restrict membership to trusted maintainers. Protect environment `code-review` for authorized reviewers where supported. If your tier lacks environment protection, enforce maintainer-only access to the entire controller. Do not grant contributors controller access. Do not configure group or project secrets. Restrict CI job token permissions.
4. Use a protected, locked, disposable Linux shell runner tagged `forgehand-review`, dedicated to the controller, with current Git and Docker. Set time, log and disk limits and discard the VM after each job. Docker access is privileged. Never use a developer laptop as a shared runner. Prebuild the trusted image on the runner before accepting jobs.

```sh
docker build -t forgehand-review:local - < ci/Dockerfile
```

## Review one request

Review the complete diff, including build scripts. In the controller choose **New pipeline** on the protected default branch. Set host, request number and reviewed_sha (full lowercase SHA). Open the blocking manual job, verify the confirmation and approve. No candidate code runs at pipeline creation. The placeholder zero SHA fails closed.

The trusted script fetches the public head ref and fails before testing if it moved. It streams the Git archive into a fresh unprivileged container with no network, host mounts, CI variables or Docker socket. Only the trusted test driver comes from the controller. Candidate builds and tests can lie or print hostile output. Review the diff independently. Submodules and LFS objects are outside this prototype. Test results apply only to the head, not a synthetic merge. Check the SHA again before merging.

## Before enabling contributions

Validate YAML in the target GitLab instance. Exercise internal and fork requests with harmless fixtures. Check that pushes start no jobs, unauthorized users cannot start or retry a job, a moved head fails and a reviewed head passes. Verify the container cannot see a dummy CI marker or reach the network. Restrict retries to reviewed, still-current heads. Do not place secrets in test fixtures.

References: [GitLab inputs](https://docs.gitlab.com/ci/inputs/), [manual job protection](https://docs.gitlab.com/ci/jobs/job_control/), [fork risks](https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/), [job tokens](https://docs.gitlab.com/ci/jobs/ci_job_token/), [GitHub PR refs](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/checking-out-pull-requests-locally).
