import boto3, os
ecs = boto3.client('ecs'); ec2 = boto3.client('ec2'); sns = boto3.client('sns')

def handler(event, context):
    alarm = event['detail']['alarmName']
    actions = []
    if 'cpu' in alarm or '5xx' in alarm:
        ecs.update_service(cluster=os.environ['CLUSTER'], service=os.environ['SERVICE'], forceNewDeployment=True)
        actions.append('restarted ECS service')
    if 'error' in alarm:
        ec2.create_tags(Resources=os.environ['INSTANCE_IDS'].split(','),
                        Tags=[{'Key': 'status', 'Value': 'investigate'}])
        actions.append('tagged EC2 instances status=investigate')
    sns.publish(TopicArn=os.environ['TOPIC_ARN'],
                Subject='ALARM: ' + alarm,
                Message='Alarm %s fired. Automated actions: %s' % (alarm, ', '.join(actions) or 'none'))
    print(alarm, actions)
    return {'alarm': alarm, 'actions': actions}
