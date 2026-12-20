from decimal import Decimal

from app.repositories.sqlite import SQLiteRepository
from app.services.geography import from_decimal, to_decimal


def test_sqlite_roundtrip(tmp_path):
    repo = SQLiteRepository(tmp_path / "repo.db")
    repo.put_item({"PK": "STATION#1", "SK": "METADATA", "name": "Demo"})
    item = repo.get_item("STATION#1", "METADATA")
    assert item["name"] == "Demo"
    rows = repo.query("STATION#1")
    assert len(rows) == 1


def test_put_if_newer(tmp_path):
    repo = SQLiteRepository(tmp_path / "repo.db")
    repo.put_if_newer(
        {"PK": "STATION#1", "SK": "LATEST#pm25", "measurement_timestamp": "2026-12-17T08:00:00Z", "value": 10}
    )
    updated = repo.put_if_newer(
        {"PK": "STATION#1", "SK": "LATEST#pm25", "measurement_timestamp": "2026-12-17T07:00:00Z", "value": 99}
    )
    assert updated is False
    item = repo.get_item("STATION#1", "LATEST#pm25")
    assert item["value"] == 10


def test_decimal_serialisation():
    encoded = to_decimal(12.5)
    assert isinstance(encoded, Decimal)
    assert from_decimal({"v": Decimal("12.5")}) == {"v": 12.5}


def test_dynamodb_decimal_with_moto():
    import boto3
    from app.repositories.dynamodb import DynamoDBRepository
    from moto import mock_aws

    with mock_aws():
        client = boto3.client("dynamodb", region_name="ap-south-1")
        client.create_table(
            TableName="clear-air-window-data",
            KeySchema=[{"AttributeName": "PK", "KeyType": "HASH"}, {"AttributeName": "SK", "KeyType": "RANGE"}],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        repo = DynamoDBRepository("clear-air-window-data", "ap-south-1")
        repo.put_item(
            {
                "PK": "STATION#1",
                "SK": "LATEST#pm25",
                "value_ug_m3": 88.4,
                "measurement_timestamp": "2026-12-17T08:00:00Z",
            }
        )
        item = repo.get_item("STATION#1", "LATEST#pm25")
        assert item["value_ug_m3"] == 88.4
