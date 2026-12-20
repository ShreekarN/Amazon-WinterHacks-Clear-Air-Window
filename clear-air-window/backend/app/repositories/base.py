from __future__ import annotations

from typing import Any, Protocol


class Repository(Protocol):
    def get_item(self, pk: str, sk: str) -> dict[str, Any] | None: ...

    def put_item(self, item: dict[str, Any], *, overwrite: bool = True) -> None: ...

    def put_if_newer(self, item: dict[str, Any], timestamp_field: str = "measurement_timestamp") -> bool: ...

    def query(
        self,
        pk: str,
        *,
        sk_prefix: str | None = None,
        sk_from: str | None = None,
        sk_to: str | None = None,
        limit: int = 500,
        reverse: bool = False,
    ) -> list[dict[str, Any]]: ...

    def batch_put(self, items: list[dict[str, Any]]) -> None: ...

    def delete_item(self, pk: str, sk: str) -> None: ...
