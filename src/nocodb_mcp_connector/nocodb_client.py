from __future__ import annotations

from typing import Any

import httpx


class NocoDBError(Exception):
    def __init__(self, message: str, status: int, body: Any):
        super().__init__(message)
        self.status = status
        self.body = body


class NocoDBClient:
    def __init__(self, base_url: str, token: str):
        if not base_url:
            raise ValueError("NOCODB_BASE_URL is required")
        if not token:
            raise ValueError("NOCODB_API_TOKEN is required")
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"xc-token": token, "Content-Type": "application/json"},
            timeout=30.0,
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: Any = None,
    ) -> Any:
        clean_query = {k: v for k, v in (query or {}).items() if v is not None}
        response = self._client.request(method, path, params=clean_query, json=body)

        try:
            data = response.json() if response.content else None
        except ValueError:
            data = None

        if response.is_error:
            message = (
                data.get("msg") if isinstance(data, dict) and "msg" in data else response.reason_phrase
            )
            raise NocoDBError(f"NocoDB API error ({response.status_code}): {message}", response.status_code, data)

        return data

    # --- Meta: workspaces / bases / tables / schema ---

    def list_workspaces(self) -> Any:
        return self._request("GET", "/api/v2/meta/workspaces")

    def list_bases(self, workspace_id: str | None = None) -> Any:
        path = f"/api/v2/meta/workspaces/{workspace_id}/bases" if workspace_id else "/api/v2/meta/bases"
        return self._request("GET", path)

    def list_tables(self, base_id: str) -> Any:
        return self._request("GET", f"/api/v2/meta/bases/{base_id}/tables")

    def get_table_schema(self, table_id: str) -> Any:
        return self._request("GET", f"/api/v2/meta/tables/{table_id}")

    # --- Records ---

    def list_records(
        self,
        table_id: str,
        *,
        view_id: str | None = None,
        where: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        sort: str | None = None,
        fields: str | None = None,
    ) -> Any:
        return self._request(
            "GET",
            f"/api/v2/tables/{table_id}/records",
            query={
                "viewId": view_id,
                "where": where,
                "limit": limit or 25,
                "offset": offset,
                "sort": sort,
                "fields": fields,
            },
        )

    def get_record(self, table_id: str, record_id: str | int) -> Any:
        return self._request("GET", f"/api/v2/tables/{table_id}/records/{record_id}")

    def count_records(self, table_id: str, where: str | None = None) -> Any:
        return self._request("GET", f"/api/v2/tables/{table_id}/records/count", query={"where": where})

    def create_records(self, table_id: str, records: dict[str, Any] | list[dict[str, Any]]) -> Any:
        """Pass a single field-map to create one record, or a list to bulk-create."""
        return self._request("POST", f"/api/v2/tables/{table_id}/records", body=records)

    def update_records(self, table_id: str, records: dict[str, Any] | list[dict[str, Any]]) -> Any:
        """Each record must include 'Id'. Pass a single object or a list to bulk-update."""
        return self._request("PATCH", f"/api/v2/tables/{table_id}/records", body=records)

    def delete_records(self, table_id: str, ids: str | int | list[str | int]) -> Any:
        """Pass a single id or a list of ids to bulk-delete."""
        body: Any = [{"Id": i} for i in ids] if isinstance(ids, list) else {"Id": ids}
        return self._request("DELETE", f"/api/v2/tables/{table_id}/records", body=body)

    # --- Linked records (relational fields) ---

    def list_linked_records(
        self,
        table_id: str,
        link_field_id: str,
        record_id: str | int,
        *,
        limit: int | None = None,
        offset: int | None = None,
    ) -> Any:
        return self._request(
            "GET",
            f"/api/v2/tables/{table_id}/links/{link_field_id}/records/{record_id}",
            query={"limit": limit, "offset": offset},
        )

    def link_records(
        self,
        table_id: str,
        link_field_id: str,
        record_id: str | int,
        related_record_ids: list[str | int],
    ) -> Any:
        body = [{"Id": i} for i in related_record_ids]
        return self._request(
            "POST", f"/api/v2/tables/{table_id}/links/{link_field_id}/records/{record_id}", body=body
        )

    def unlink_records(
        self,
        table_id: str,
        link_field_id: str,
        record_id: str | int,
        related_record_ids: list[str | int],
    ) -> Any:
        body = [{"Id": i} for i in related_record_ids]
        return self._request(
            "DELETE", f"/api/v2/tables/{table_id}/links/{link_field_id}/records/{record_id}", body=body
        )
