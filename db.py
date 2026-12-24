import hashlib
import os
import time
import uuid

import boto3
from botocore.exceptions import BotoCoreError

TABLE = os.getenv("TABLE_NAME", "gateway")
ENDPOINT = os.getenv("DYNAMODB_ENDPOINT")
client = boto3.client("dynamodb", endpoint_url=ENDPOINT, region_name="ap-southeast-2")


def setup():
    # Di laptop tabel dibuat otomatis. Di AWS nanti dibuat oleh Terraform.
    if not ENDPOINT:
        return
    for _ in range(30):
        try:
            client.create_table(
                TableName=TABLE,
                KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
                BillingMode="PAY_PER_REQUEST",
            )
            return
        except client.exceptions.ResourceInUseException:
            return
        except BotoCoreError:
            time.sleep(1)
    raise RuntimeError("DynamoDB tidak bisa dihubungi")


def take_quota(api_key, limit):
    try:
        client.update_item(
            TableName=TABLE,
            Key={"pk": {"S": f"usage#{api_key}"}},
            UpdateExpression="ADD terpakai :n",
            ConditionExpression="attribute_not_exists(terpakai) OR terpakai < :batas",
            ExpressionAttributeValues={":n": {"N": "1"}, ":batas": {"N": str(limit)}},
        )
        return True
    except client.exceptions.ConditionalCheckFailedException:
        return False


def refund_quota(api_key):
    client.update_item(
        TableName=TABLE,
        Key={"pk": {"S": f"usage#{api_key}"}},
        UpdateExpression="ADD terpakai :n",
        ExpressionAttributeValues={":n": {"N": "-1"}},
    )


def _cache_key(api_key, message):
    digest = hashlib.sha256(message.strip().lower().encode()).hexdigest()
    return {"pk": {"S": f"cache#{api_key}#{digest}"}}


def cache_get(api_key, message):
    item = client.get_item(TableName=TABLE, Key=_cache_key(api_key, message)).get("Item")
    if item and int(item["expires_at"]["N"]) > time.time():
        return item["answer"]["S"]
    return None


def cache_put(api_key, message, answer, ttl=3600):
    client.put_item(
        TableName=TABLE,
        Item={
            **_cache_key(api_key, message),
            "answer": {"S": answer},
            "expires_at": {"N": str(int(time.time()) + ttl)},
        },
    )


def add_log(team, provider):
    client.put_item(
        TableName=TABLE,
        Item={"pk": {"S": f"log#{uuid.uuid4()}"}, "team": {"S": team}, "provider": {"S": provider}},
    )


def get_logs():
    result = client.scan(
        TableName=TABLE,
        FilterExpression="begins_with(pk, :p)",
        ExpressionAttributeValues={":p": {"S": "log#"}},
    )
    return [{"team": i["team"]["S"], "provider": i["provider"]["S"]} for i in result["Items"]]