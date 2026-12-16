# Observability-as-a-Service on AWS

Centralized monitoring, logging and automated response for a three-tier app (EC2 web tier, ECS Fargate app tier, RDS MySQL data tier) in ap-southeast-1.

## Flow
Logs and metrics -> CloudWatch -> alarms (ECS CPU, ALB 5xx %, ErrorCount) -> EventBridge -> Lambda (restart ECS service, tag EC2 `status=investigate`) -> SNS email to on-call.

## Contents
- `app/` Flask app (`/health`, `/error`, `/slow`, `/db`, `/cpu`) with X-Ray, Dockerfile, task definition
- `lambda/` remediation function
- `cloudwatch/` alarm commands, ALB 5xx metric math, dashboard JSON
- `iam/` Lambda role trust and permissions policies
- `docs/` report and screenshots

## Notes
No secrets are stored here. The database password belongs in Secrets Manager.
