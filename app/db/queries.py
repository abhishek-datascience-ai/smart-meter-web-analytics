import re
from typing import Dict, Optional, Tuple

from app.core.config import settings


VALID_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_\.]*$")


def _get_validated_source_table() -> str:
    source_table = settings.SOURCE_TABLE.strip()

    if not VALID_IDENTIFIER_PATTERN.match(source_table):
        raise ValueError(
            f"Invalid SOURCE_TABLE value: {source_table}. "
            "Use only letters, numbers, underscores, and optional schema.table format."
        )

    return source_table


def get_meter_data_query(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: Optional[int] = None,
) -> Tuple[str, Dict[str, object]]:
    """
    Build a parameterized SQL query for smart meter interval data extraction
    using the actual source schema of meter_readings.
    """
    source_table = _get_validated_source_table()

    query = f"""
        SELECT
            meter_id,
            timestamp AS reading_timestamp,
            consumption_kwh,
            voltage,
            current,
            region
        FROM {source_table}
        WHERE 1=1
    """

    params: Dict[str, object] = {}

    if start_date:
        query += "\n AND timestamp >= :start_date"
        params["start_date"] = start_date

    if end_date:
        query += "\n AND timestamp < :end_date"
        params["end_date"] = end_date

    query += "\n ORDER BY meter_id ASC, timestamp ASC"

    if limit is not None:
        query += "\n LIMIT :limit"
        params["limit"] = limit

    return query, params