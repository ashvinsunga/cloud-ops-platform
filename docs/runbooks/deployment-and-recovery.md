# Deployment and Recovery Runbook

## 1. Purpose

This runbook documents how to deploy, verify, troubleshoot, and roll back the Cloud Operations and Incident Response Platform API running on AWS EC2.

## 2. Environment

| Item | Value |
|---|---|
| AWS Region | `us-east-1` |
| EC2 Instance ID | `i-043aee5f5f8c8d74d` |
| GitHub Repository | `ashvinsunga/cloud-ops-platform` |
| EC2 Project Directory | `/home/ssm-user/cloud-ops-platform` |
| API Container | `cloud-ops-api` |
| API Health Endpoint | `http://127.0.0.1:8000/health` |
| CloudWatch Log Group | `/cloud-ops-platform/api` |
| Container User | `10001:1001` |

## 3. Prerequisites

Before deploying or recovering the application, ensure you have:

- Access to the EC2 instance through AWS Systems Manager Session Manager.
- Access to the GitHub repository.
- Permission to execute Docker commands on the EC2 instance.
- Access to CloudWatch Logs for troubleshooting.

The instance does not require inbound SSH access for this procedure.

## 4. Deployment Procedure

Run the following commands in an EC2 Systems Manager session.

### Step 1: Navigate to the project directory

```bash
cd /home/ssm-user/cloud-ops-platform
```

### Step 2: Pull the latest code

```bash
git pull --ff-only origin main
git log -1 --oneline
```

The pull updates the local checkout from the GitHub `main` branch without creating a merge commit. Record the displayed commit so the deployed version can be identified.

If the pull fails, investigate the problem before proceeding.

### Step 3: Build the API Docker image

```bash
sudo docker compose build api
```

This builds the API image using the project's Dockerfile. If the build fails, do not proceed with the deployment.

### Step 4: Recreate the API container

```bash
sudo docker compose up -d --no-deps api
```

This recreates the API service using the built image without starting or recreating other Compose services.

The service is configured with the `unless-stopped` restart policy.

## 5. Deployment Verification

### Step 1: Verify container status, health, and user

```bash
sudo docker inspect cloud-ops-api \
  --format 'Status={{.State.Status}} Health={{.State.Health.Status}} User={{.Config.User}}'
```

Expected result:

- `Status=running`
- `Health=healthy`
- `User=10001:1001`

Allow the configured health-check startup period and retries before treating the container as unhealthy.

### Step 2: Test the API health endpoint

```bash
curl -i http://127.0.0.1:8000/health
```

Expected result: HTTP `200 OK` with a response indicating that the API is healthy.

If the request fails, inspect the container logs and health-check details.

### Step 3: Test the application-level API health check

The API returns JSON containing a `status` field. The monitoring function parses this JSON and checks whether the status is `healthy`.

```bash
sudo docker exec cloud-ops-api python -c \
  'from app.health_check import check_service; print(check_service("api", "http://127.0.0.1:8000/health"))'
```

Expected result:

```text
{'service': 'api', 'status': 'healthy', 'http_status': 200}
```

This command tests the API health-check function inside the running container. It does not run the full monitoring script or create incident records. The full monitoring script currently checks only the deployed API and can create an incident record if the API is unhealthy or unreachable.

## 6. Troubleshooting

### Check application logs

```bash
sudo docker logs --tail 100 cloud-ops-api
```

Review recent output for application startup errors, exceptions, permission problems, or other failures.

### Inspect health-check results

```bash
sudo docker inspect cloud-ops-api \
  --format '{{json .State.Health}}'
```

Review the health status and recent health-check results.

### Review CloudWatch Logs

1. Open the AWS Management Console.
2. Select the `us-east-1` Region.
3. Navigate to **CloudWatch → Logs → Log groups**.
4. Open `/cloud-ops-platform/api`.
5. Inspect the relevant log stream around the time of the failure.

The API's Docker logging configuration sends container logs to this CloudWatch log group through the `awslogs` logging driver.

### Check data-directory permissions

```bash
sudo docker exec cloud-ops-api sh -c \
  'id; test -w /app/data && echo "Data directory writable" || echo "Data directory not writable"'
```

The API runs as a non-root user. Its mounted data directory must be writable by the container user.

If the directory is not writable, inspect the host directory's ownership and permissions before changing them.

## 7. Recovery Procedure

If the API becomes unhealthy or stops responding:

1. Check the container status and health-check results.
2. Review recent application logs.
3. Determine whether the failure began after a deployment.
4. Verify that the expected application version and image were deployed.
5. Correct the identified issue or roll back to a previously verified commit.
6. Repeat the deployment verification steps.

Avoid repeatedly restarting the container without investigating the cause.

If a deployment completes but the API fails health verification, treat the deployment as unsuccessful.

1. Inspect the container status and health-check results.
2. Review application logs to identify the failure.
3. If the new application version caused the failure, follow the rollback procedure in Section 8.
4. Repeat the deployment verification steps and confirm the API is healthy before considering recovery complete.

Do not assume Docker's restart policy will restore the previous application version.

If the image build fails, check the existing container before taking further action. A failed build does not necessarily mean the currently running container has stopped.

## 8. Rollback Procedure

Use this procedure when a deployment must be reversed. Replace `<known-good-commit>` with the commit hash of a previously verified working version.

### Step 1: Record the current deployment

```bash
cd /home/ssm-user/cloud-ops-platform
git log -5 --oneline
sudo docker inspect cloud-ops-api \
  --format 'Image={{.Config.Image}} Status={{.State.Status}}'
```

Record the current version and relevant failure details.

### Step 2: Check out the known-good commit

Before checking out the rollback commit, verify that the working tree is clean:

```bash
git status --short
```

If this command displays any changes, stop and investigate or preserve them before proceeding. Do not discard uncommitted work.

Checking out a specific commit places Git in a detached HEAD state. This is intentional for a temporary rollback; avoid making new commits in this state.

```bash
git fetch origin
git cat-file -e "<known-good-commit>^{commit}"
git checkout --detach <known-good-commit>
```

The commit verification command must succeed before proceeding to checkout. If it fails, confirm the commit hash and investigate before continuing.

This checks out a specific commit rather than a branch. It is appropriate for a temporary rollback, but it is not the normal development workflow.

### Step 3: Rebuild and redeploy

```bash
sudo docker compose build api
sudo docker compose up -d --no-deps api
```

If the image build fails, investigate before continuing.

### Step 4: Verify recovery

```bash
sudo docker inspect cloud-ops-api \
  --format 'Status={{.State.Status}} Health={{.State.Health.Status}} User={{.Config.User}}'

curl -i http://127.0.0.1:8000/health
```

Review the application logs if the container is unhealthy or the endpoint does not return a successful response.

### Step 5: Return to the main branch

When the temporary rollback is no longer needed:

```bash
git checkout main
git pull --ff-only origin main
```

Do not perform another deployment until you have identified the intended version.

## 9. Data Preservation

The Compose configuration mounts the host directory `./data` into the container at `/app/data`.

Application data stored in the host directory is separate from the container image and remains available when the API container is recreated.

Important precautions:

- Do not delete the host `data/` directory during deployment or rollback.
- Do not use `docker compose down -v` as a routine recovery step.
- Do not overwrite incident data when rebuilding the image.
- Inspect the actual data files and create an appropriate backup before operations that could modify or delete them.

The application currently uses JSON-file storage. Rolling back the application code does not automatically reverse changes already made to the JSON data.

### Back up incident data before risky operations

Before a rollback or any operation that may modify or delete incident data:

1. Confirm whether `data/incidents.json` exists.
2. If it exists, copy it to a separate backup location outside the project's `data/` directory.
3. Confirm that the backup file exists and is readable before proceeding.
4. Preserve the backup until the operation has been verified.

Do not assume that rolling back application code also restores a previous version of the incident data.

## 10. Operational Notes

- Deploy from a known Git commit.
- Keep the API container running as a non-root user.
- Keep the Docker health check enabled.
- Use CloudWatch Logs to investigate application failures.
- Verify the deployment after each update.
- Treat incident data separately from application code and container images.
- Infrastructure provisioning with Terraform is outside the scope of this manual deployment procedure.