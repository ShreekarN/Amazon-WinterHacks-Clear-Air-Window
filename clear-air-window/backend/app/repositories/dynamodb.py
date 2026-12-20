from __future__ import annotations

from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from app.services.geography import from_decimal


def _encode(value: Any) -> Any:
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: _encode(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_encode(v) for v in value]
    return value


def _decode(value: Any) -> Any:
    return from_decimal(value)


class DynamoDBRepository:
    def __init__(self, table_name: str, region: str) -> None:
        self.table_name = table_name
        resource = boto3.resource("dynamodb", region_name=region)
        self.table = resource.Table(table_name)

    def get_item(self, pk: str, sk: str) -> dict[str, Any] | None:
        response = self.table.get_item(Key={"PK": pk, "SK": sk})
        item = response.get("Item")
        return _decode(item) if item else None

    def put_item(self, item: dict[str, Any], *, overwrite: bool = True) -> None:
        encoded = _encode(item)
        if overwrite:
            self.table.put_item(Item=encoded)
            return
        try:
            self.table.put_item(
                Item=encoded,
                ConditionExpression="attribute_not_exists(PK) AND attribute_not_exists(SK)",
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise

    def put_if_newer(self, item: dict[str, Any], timestamp_field: str = "measurement_timestamp") -> bool:
        encoded = _encode(item)
        incoming = str(item.get(timestamp_field) or "")
        try:
            self.table.put_item(
                Item=encoded,
                ConditionExpression=("attribute_not_exists(PK) OR attribute_not_exists(#ts) OR #ts <= :incoming"),
                ExpressionAttributeNames={"#ts": timestamp_field},
                ExpressionAttributeValues={":incoming": incoming},
            )
            return True
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise

    def query(
        self,
        pk: str,
        *,
        sk_prefix: str | None = None,
        sk_from: str | None = None,
        sk_to: str | None = None,
        limit: int = 500,
        reverse: bool = False,
    ) -> list[dict[str, Any]]:
        condition = Key("PK").eq(pk)
        range_from = sk_from
        range_to = sk_to
        if sk_prefix and not range_from:
            range_from = sk_prefix
        if sk_prefix and not range_to:
            range_to = f"{sk_prefix}\uffff"
        if range_from and range_to:
            condition = condition & Key("SK").between(range_from, range_to)
        elif range_from:
            condition = condition & Key("SK").gte(range_from)
        elif range_to:
            condition = condition & Key("SK").lte(range_to)
        elif sk_prefix:
            condition = condition & Key("SK").begins_with(sk_prefix)

        items: list[dict[str, Any]] = []
        kwargs: dict[str, Any] = {
            "KeyConditionExpression": condition,
            "Limit": max(1, min(limit, 1000)),
            "ScanIndexForward": not reverse,
        }
        while True:
            response = self.table.query(**kwargs)
            items.extend(_decode(item) for item in response.get("Items", []))  # type: ignore[arg-type]
            last = response.get("LastEvaluatedKey")
            if not last or len(items) >= limit:
                break
            kwargs["ExclusiveStartKey"] = last
        return items[:limit]

    def batch_put(self, items: list[dict[str, Any]]) -> None:
        with self.table.batch_writer() as batch:
            for item in items:
                batch.put_item(Item=_encode(item))

    def delete_item(self, pk: str, sk: str) -> None:
        self.table.delete_item(Key={"PK": pk, "SK": sk})
