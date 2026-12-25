import os

import boto3
from botocore.exceptions import BotoCoreError, ClientError

ENABLED = os.getenv("METRICS") == "on"
client = boto3.client("cloudwatch", region_name="ap-southeast-2")


def ai_failed(provider):
    if not ENABLED:
        return
    try:
        client.put_metric_data(
            Namespace="AIGateway",
            MetricData=[{
                "MetricName": "AIGagal",
                "Dimensions": [{"Name": "Provider", "Value": provider}],
                "Value": 1,
            }],
        )
    except (BotoCoreError, ClientError) as error:
        # Alert yang gagal tidak boleh ikut menggagalkan pertanyaan.
        print(f"Gagal kirim metrik: {error}")