# Cloud Operations and Incident Response Platform

A hands-on cloud engineering project that demonstrates application health monitoring, incident tracking, containerized deployment, AWS operations, and operational recovery procedures.

## Project Goals

- Monitor application health through API endpoints and Docker health checks.
- Record and manage service incidents.
- Containerize the application using Docker and Docker Compose.
- Deploy the application to AWS EC2.
- Collect application logs and configure monitoring and alerting with Amazon CloudWatch.
- Apply security practices, including running the API as a non-root container user.
- Document deployment, troubleshooting, and recovery procedures.

## Technology Stack

- **Language:** Python 3.12
- **API:** FastAPI
- **Containerization:** Docker and Docker Compose
- **Cloud Platform:** AWS EC2
- **Monitoring and Logging:** Amazon CloudWatch
- **Alerting:** CloudWatch Alarms and Amazon SNS
- **Version Control:** Git and GitHub
- **CI:** GitHub Actions
- **Testing and Linting:** pytest and Ruff

## Current Capabilities

- API health endpoint.
- Incident creation and tracking.
- Incident status and severity filtering.
- Paginated incident retrieval.
- Incident summaries and resolution-time tracking.
- Docker health checks and container restart policy (`unless-stopped`).
- Non-root API container execution.
- Automated tests and code linting through GitHub Actions.
- CloudWatch log collection, metric filtering, alarm evaluation, and SNS email notifications.
- Manual deployment and recovery documentation.

## AWS Deployment

The API is deployed on an AWS EC2 instance and managed through AWS Systems Manager Session Manager.

The deployment uses Docker Compose, with application logs forwarded to CloudWatch Logs. A CloudWatch metric filter detects error messages, and an alarm can notify subscribers through Amazon SNS when the configured threshold is reached.

The EC2 security group has no inbound rules. Administrative access uses Systems Manager rather than requiring inbound SSH access.

## Architecture

```text
Developer
   |
   v
GitHub Repository -----> GitHub Actions CI
   |
   v
AWS EC2
   |
   v
Docker Compose
   |
   v
FastAPI Incident API
   |                |
   v                v
Host-mounted     Docker health check
JSON incident        |
data                 v
                 Container health
                 status

Container logs
   |
   v
CloudWatch Logs
   |
   v
Metric Filter --> CloudWatch Alarm --> Amazon SNS Email

Administrative access: AWS Systems Manager Session Manager
```

Incident records are stored in a JSON file on the EC2 host and mounted into the API container. This keeps the data separate from the container image, but it is not a substitute for a database or an independent backup strategy.

The Docker health check reports the API container's health. The application-level health-check script checks the configured API endpoint and can create incident records when the API is unhealthy or unreachable.

## Operational Evidence

- **Application quality:** Ruff linting passes and all 42 automated tests pass.
- **Deployment:** API deployed to EC2 using Docker Compose.
- **Security:** API runs as a non-root container user; the EC2 security group has no inbound rules.
- **Access:** Administrative access uses Systems Manager Session Manager rather than inbound SSH.
- **Monitoring:** Container logs are forwarded to CloudWatch Logs, with a metric filter, alarm, and SNS email notification configured and tested.
- **Recovery:** Container recovery and incident-data persistence across container recreation have been verified.
- **Documentation:** Deployment, verification, troubleshooting, rollback, and data-preservation procedures are documented in the runbook.

## Documentation

- [Deployment and Recovery Runbook](docs/runbooks/deployment-and-recovery.md) — deployment, verification, troubleshooting, rollback, and data-preservation procedures.

## Development Roadmap

- [x] Build the service health checker and incident API.
- [x] Containerize the API with Docker and Docker Compose.
- [x] Add automated testing and CI.
- [x] Deploy the API to AWS EC2.
- [x] Configure CloudWatch logging, metrics, alarms, and SNS notifications.
- [x] Add Docker health checks and non-root container execution.
- [x] Document deployment and recovery procedures.
- [ ] Introduce PostgreSQL for persistent structured incident storage.
- [ ] Provision infrastructure using Terraform.
- [ ] Expand operational testing with realistic failure scenarios.

## Project Status

**Current stage:** Manual AWS deployment, monitoring, and operational documentation.

The project is being developed incrementally, with emphasis on practical cloud operations, troubleshooting, security, and documented recovery procedures.