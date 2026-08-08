from __future__ import annotations

from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from pydantic import Field

from .nocodb_client import NocoDBClient

RecordId = str | int


def create_mcp_server(client: NocoDBClient) -> MCPServer:
    mcp = MCPServer(name="nocodb-mcp-connector", version="0.1.0")

    @mcp.tool()
    def list_workspaces() -> Any:
        """List NocoDB workspaces visible to this API token. Only relevant on NocoDB Cloud;
        self-hosted OSS instances typically don't use workspaces — call list_bases directly instead."""
        return client.list_workspaces()

    @mcp.tool()
    def list_bases(
        workspace_id: Annotated[
            str | None, Field(description="Workspace ID, from list_workspaces (Cloud only)")
        ] = None,
    ) -> Any:
        """List NocoDB bases (projects) visible to this API token. Pass workspace_id on NocoDB
        Cloud if you have multiple workspaces; omit it for self-hosted OSS instances."""
        return client.list_bases(workspace_id)

    @mcp.tool()
    def list_tables(base_id: Annotated[str, Field(description="Base ID, from list_bases")]) -> Any:
        """List tables within a NocoDB base, including each table's id, name, and type."""
        return client.list_tables(base_id)

    @mcp.tool()
    def get_table_schema(table_id: Annotated[str, Field(description="Table ID, from list_tables")]) -> Any:
        """Get full schema for a table: its fields/columns, types, options (e.g. select choices),
        and relational (Links) fields with their linkFieldId. Call this before creating/updating
        records so you know valid field names and link field ids."""
        return client.get_table_schema(table_id)

    @mcp.tool()
    def list_records(
        table_id: Annotated[str, Field(description="Table ID, from list_tables")],
        where: Annotated[
            str | None,
            Field(description="NocoDB filter expression, e.g. (Status,eq,Done)~and(Priority,eq,High)"),
        ] = None,
        sort: Annotated[str | None, Field(description="Comma-separated sort fields, e.g. -CreatedAt,Name")] = None,
        fields: Annotated[str | None, Field(description="Comma-separated field names to return")] = None,
        limit: Annotated[int | None, Field(description="Max records to return (default 25)", gt=0, le=1000)] = None,
        offset: Annotated[int | None, Field(description="Number of records to skip", ge=0)] = None,
        view_id: Annotated[str | None, Field(description="Restrict results to a specific view")] = None,
    ) -> Any:
        """List records from a table, with optional filtering, sorting, field selection, and pagination."""
        return client.list_records(
            table_id, where=where, sort=sort, fields=fields, limit=limit, offset=offset, view_id=view_id
        )

    @mcp.tool()
    def get_record(table_id: str, record_id: RecordId) -> Any:
        """Get a single record by its Id."""
        return client.get_record(table_id, record_id)

    @mcp.tool()
    def count_records(table_id: str, where: str | None = None) -> Any:
        """Count records in a table, optionally matching a filter."""
        return client.count_records(table_id, where)

    @mcp.tool()
    def create_records(
        table_id: str,
        records: Annotated[
            dict[str, Any] | list[dict[str, Any]],
            Field(
                description="Single field-map (field name -> value, using field names from "
                "get_table_schema) to create one record, or a list of field-maps to batch-create."
            ),
        ],
    ) -> Any:
        """Create one or more records in a table."""
        return client.create_records(table_id, records)

    @mcp.tool()
    def update_records(
        table_id: str,
        records: Annotated[
            dict[str, Any] | list[dict[str, Any]],
            Field(
                description="Single record object (must include Id, plus fields to change), "
                "or a list of such objects to batch-update."
            ),
        ],
    ) -> Any:
        """Update one or more existing records. Each record object must include its Id plus the
        fields to change."""
        return client.update_records(table_id, records)

    @mcp.tool()
    def delete_records(
        table_id: str,
        ids: Annotated[
            RecordId | list[RecordId], Field(description="A single record Id, or a list of Ids to batch-delete.")
        ],
    ) -> Any:
        """Delete one or more records by Id."""
        return client.delete_records(table_id, ids)

    @mcp.tool()
    def list_linked_records(
        table_id: str,
        link_field_id: Annotated[str, Field(description="The link field's id, from get_table_schema")],
        record_id: RecordId,
        limit: Annotated[int | None, Field(gt=0, le=1000)] = None,
        offset: Annotated[int | None, Field(ge=0)] = None,
    ) -> Any:
        """List the records currently linked to a given record through a relational (Links) field."""
        return client.list_linked_records(table_id, link_field_id, record_id, limit=limit, offset=offset)

    @mcp.tool()
    def link_records(
        table_id: str,
        link_field_id: Annotated[str, Field(description="The link field's id, from get_table_schema")],
        record_id: Annotated[RecordId, Field(description="The record to link from")],
        related_record_ids: Annotated[list[RecordId], Field(description="Ids of the records to link to record_id")],
    ) -> Any:
        """Link one or more existing records to a given record through a relational (Links) field
        (e.g. attach child records to a parent)."""
        return client.link_records(table_id, link_field_id, record_id, related_record_ids)

    @mcp.tool()
    def unlink_records(
        table_id: str,
        link_field_id: Annotated[str, Field(description="The link field's id, from get_table_schema")],
        record_id: Annotated[RecordId, Field(description="The record to unlink from")],
        related_record_ids: Annotated[
            list[RecordId], Field(description="Ids of the related records to unlink from record_id")
        ],
    ) -> Any:
        """Remove a link between a record and one or more related records through a relational
        (Links) field."""
        return client.unlink_records(table_id, link_field_id, record_id, related_record_ids)

    return mcp
