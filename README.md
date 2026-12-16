 # AWS Observability-as-a-Service

Centralized monitoring, logging and automated response for a three-tier application on AWS (Singapore, `ap-southeast-1`). Built as a capstone project for a Kenyan company scenario: see what is happening across every tier, spot problems early, and let the system react automatically when something breaks.

## Architecture

![Architecture](docs/screenshots/architecture.png)

**Flow:** logs and metrics from EC2, ECS and RDS go to CloudWatch. A log metric filter turns `ERROR` lines into a custom `ErrorCount` metric. Three alarms watch ECS CPU, ALB 5xx percentage and `ErrorCount`. When an alarm enters the `ALARM` state, EventBridge invokes a Lambda function that remediates and notifies on-call through SNS.

## What was built

| Tier / layer | Service | Purpose |
|---|---|---|
| Web | EC2 (Amazon Linux 2023) running Apache | Web tier with the CloudWatch Agent shipping system metrics and Apache logs |
| Application | ECS Fargate (Flask app) behind an Application Load Balancer | Business logic with `/health`, `/error`, `/slow`, `/db` and `/cpu` endpoints for generating test failures |
| Data | RDS for MySQL in private subnets | Database tier with slow query logging, Enhanced Monitoring and Performance Insights |
| Logs | CloudWatch Logs | `/capstone/app`, `/capstone/xray` and web tier groups |
| Metrics | CloudWatch Metrics, Container Insights | ECS, ALB, RDS and agent metrics, plus custom `ErrorCount` |
| Tracing | AWS X-Ray (daemon sidecar container) | Latency through the application tier |
| Detection | 3 CloudWatch Alarms | ECS CPU, ALB 5xx %, ErrorCount |
| Response | EventBridge, Lambda, SNS | Restart ECS service, tag EC2 instance, email on-call |

## Repository structure

```
.
├── app/                    Flask app, Dockerfile, ECS task definition
├── lambda/                 Remediation function (lambda_function.py)
├── cloudwatch/             alarms.sh, metrics.json (ALB 5xx math), dash.json (dashboard)
├── iam/                    Lambda role trust and permissions policies
├── docs/screenshots/       Evidence screenshots used below
└── README.md
```

## Application tier

The Flask app runs on ECS Fargate with two containers in one task: the app and the X-Ray daemon sidecar. The ALB forwards traffic to the app on port 8080 and health checks `/health`.

![ECS service](docs/screenshots/ecs-service.png)

![Target group with a healthy target](docs/screenshots/target-health.png)

The EC2 web tier runs Apache with the CloudWatch Agent.

![EC2 web tier instance](docs/screenshots/instance.png)

## Centralized logging

Container logs reach CloudWatch through the `awslogs` driver, and the EC2 agent ships the Apache logs.

![CloudWatch log groups](docs/screenshots/log-groups.png)

**Saved Logs Insights query** (`error-spike-detection`), which counts errors per minute so a failure shows up as a clear peak:

```
fields @timestamp, @message
| filter @message like /ERROR|Exception/
| stats count() as errors by bin(1m)
| sort @timestamp desc
```

## Tracing with X-Ray

The X-Ray SDK in the Flask app sends segments to the daemon sidecar on UDP 2000. The service map and traces show latency through the application tier (the `/slow` endpoint adds a 3 second delay for demonstration).

![X-Ray traces](docs/screenshots/traces.png)

![X-Ray trace details](docs/screenshots/x-ray-traces.png)

![X-Ray daemon log](docs/screenshots/x-ray-log.png)

## Alarms and automated response

| Alarm | Condition | Automated action |
|---|---|---|
| `capstone-ecs-cpu-high` | ECS `CPUUtilization` above 80% | Lambda restarts the ECS service, SNS email |
| `capstone-alb-5xx-high` | ALB target 5xx above 5% of requests (metric math) | Lambda restarts the ECS service, SNS email |
| `capstone-error-count-high` | `ErrorCount` above 10 in 5 minutes | Lambda tags the EC2 instance `status=investigate`, SNS email |

The three alarms in their normal state:

![Alarms in OK state](docs/screenshots/alarms-ok.png)

An EventBridge rule matches every alarm whose name starts with `capstone-` entering `ALARM` and invokes the Lambda function:

```json
{
  "source": ["aws.cloudwatch"],
  "detail-type": ["CloudWatch Alarm State Change"],
  "detail": {
    "alarmName": [{"prefix": "capstone-"}],
    "state": {"value": ["ALARM"]}
  }
}
```

![EventBridge rule](docs/screenshots/event-bridge.png)

The Lambda function decides what to do from the alarm name, then publishes a summary to SNS:

![Lambda remediation function](docs/screenshots/lambda.png)

![SNS alarm email](docs/screenshots/sns-email.png)

<!-- Add after the failure test:
![Alarms in ALARM state](docs/screenshots/alarms-in-alarm.png)
![EC2 tagged status=investigate](docs/screenshots/ec2-tag.png)
![CloudWatch dashboard](docs/screenshots/dashboard.png)
-->

## Mock failure test

1. Send a burst of requests to the `/error` endpoint to produce HTTP 500 responses and `ERROR` log lines.
2. Call `/cpu?s=300` to load the container.
3. Watch the alarms move from `OK` to `ALARM`, EventBridge invoke the Lambda, a new ECS deployment start, and the SNS email arrive.
4. Review the incident window on the CloudWatch dashboard.

```bash
for i in $(seq 1 60); do curl -s -o /dev/null http://<ALB-DNS>/error; done
curl -s "http://<ALB-DNS>/cpu?s=300"
```

## Reproduce

Create the log groups first (`/capstone/app`, `/capstone/xray`), otherwise the ECS tasks fail on start.

```bash
# alarms (see cloudwatch/alarms.sh)
bash cloudwatch/alarms.sh

# dashboard
aws cloudwatch put-dashboard --dashboard-name capstone-observability --dashboard-body file://cloudwatch/dash.json
```

Replace the `<ACCOUNT_ID>`, `<RDS_ENDPOINT>` and `<SECRETS_MANAGER_ARN>` placeholders in `app/task-definition.json` before registering it.

## Lessons learned

- Log groups must exist before ECS tasks start, or the tasks stop with a `ResourceInitializationError`.
- Fargate tasks in public subnets need a public IP to pull images from ECR.
- Metrics such as `HTTPCode_Target_5XX_Count` only appear after the first event, so alarms begin in `INSUFFICIENT_DATA`.
- Console wizards can create resources with unexpected defaults (instance size, add-ons), so check cost estimates before creating a database.

## What I would improve next

- Stream logs through Kinesis Data Firehose to S3 and query them with Athena for long-term analysis.
- Use composite alarms and anomaly detection to reduce alert noise.
- Move the database password to AWS Secrets Manager and scope the Lambda role to specific resources.
- Add a runbook link to each alarm notification.

## Cleanup

Delete the ECS service and cluster, ALB and target group, EC2 instance, RDS instance, alarms, dashboard, Lambda, EventBridge rule, SNS topic, ECR repository, log groups and IAM roles when finished, to avoid charges.

## Security note

No credentials or passwords are stored in this repository. The database password is a placeholder and belongs in Secrets Manager.