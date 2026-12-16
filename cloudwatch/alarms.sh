#!/bin/bash
# ECS CPU alarm
aws cloudwatch put-metric-alarm --region ap-southeast-1 --alarm-name capstone-ecs-cpu-high --namespace AWS/ECS --metric-name CPUUtilization --dimensions Name=ClusterName,Value=capstone-cluster Name=ServiceName,Value=capstone-app-svc --statistic Average --period 60 --evaluation-periods 1 --datapoints-to-alarm 1 --threshold 80 --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching
# ErrorCount alarm (custom metric from log metric filter on /capstone/app)
aws cloudwatch put-metric-alarm --region ap-southeast-1 --alarm-name capstone-error-count-high --namespace Custom/App --metric-name ErrorCount --statistic Sum --period 300 --evaluation-periods 1 --datapoints-to-alarm 1 --threshold 10 --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching
# ALB 5xx percentage alarm (metric math, see metrics.json)
aws cloudwatch put-metric-alarm --region ap-southeast-1 --alarm-name capstone-alb-5xx-high --comparison-operator GreaterThanThreshold --threshold 5 --evaluation-periods 1 --datapoints-to-alarm 1 --treat-missing-data notBreaching --metrics file://metrics.json
