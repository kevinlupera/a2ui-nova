"""CDK app: one container Lambda (FastAPI + built web client) behind a streaming Function URL."""
import os

import aws_cdk as cdk
from aws_cdk import aws_ecr_assets as ecr_assets
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs

MODEL_ID = os.environ.get("MODEL_ID", "us.amazon.nova-pro-v1:0")

app = cdk.App()
stack = cdk.Stack(app, "A2uiNovaDemo")

fn = lambda_.DockerImageFunction(
    stack,
    "Agent",
    code=lambda_.DockerImageCode.from_image_asset(
        "..", platform=ecr_assets.Platform.LINUX_ARM64
    ),
    architecture=lambda_.Architecture.ARM_64,
    memory_size=1024,
    timeout=cdk.Duration.seconds(120),
    environment={"AWS_LWA_INVOKE_MODE": "response_stream", "MODEL_ID": MODEL_ID},
    log_group=logs.LogGroup(
        stack, "Logs", retention=logs.RetentionDays.ONE_WEEK, removal_policy=cdk.RemovalPolicy.DESTROY
    ),
)

# Nova is called through a cross-region inference profile, which routes to
# foundation models in several us-* regions: allow both resource types.
fn.add_to_role_policy(
    iam.PolicyStatement(
        actions=["bedrock:InvokeModelWithResponseStream"],
        resources=[
            f"arn:aws:bedrock:*:{stack.account}:inference-profile/{MODEL_ID}",
            f"arn:aws:bedrock:*::foundation-model/{MODEL_ID.split('.', 1)[1]}",
        ],
    )
)

url = fn.add_function_url(
    auth_type=lambda_.FunctionUrlAuthType.NONE,
    invoke_mode=lambda_.InvokeMode.RESPONSE_STREAM,
)
cdk.CfnOutput(stack, "DemoUrl", value=url.url)

app.synth()
