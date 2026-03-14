import argparse
import os
from datetime import date, timedelta
from typing import Optional, Tuple

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.db.connection import get_engine, test_connection
from app.db.queries import get_meter_data_query


def resolve_date_window(
    start_date: Optional[str],
    end_date: Optional[str],
    last_n_days: Optional[int],
) -> Tuple[Optional[str], Optional[str]]:
    """
    Resolve extraction date window.
    If explicit dates are not provided, compute a rolling last_n_days window.
    """
    if start_date and end_date:
        return start_date, end_date

    if start_date or end_date:
        return start_date, end_date

    if last_n_days is not None and last_n_days > 0:
        end_dt = date.today() + timedelta(days=1)
        start_dt = end_dt - timedelta(days=last_n_days)
        return start_dt.isoformat(), end_dt.isoformat()

    return None, None


def export_meter_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    last_n_days: Optional[int] = None,
    limit: Optional[int] = None,
    output_file: Optional[str] = None,
) -> None:
    output_path = output_file or settings.OUTPUT_RAW_FILE

    resolved_start_date, resolved_end_date = resolve_date_window(
        start_date=start_date,
        end_date=end_date,
        last_n_days=last_n_days,
    )

    try:
        test_connection()
        engine = get_engine()

        query, params = get_meter_data_query(
            start_date=resolved_start_date,
            end_date=resolved_end_date,
            limit=limit,
        )

        with engine.connect() as connection:
            df = pd.read_sql(text(query), connection, params=params)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False)

        print("Data export completed successfully.")
        print(f"Source table: {settings.SOURCE_TABLE}")
        print(f"Start date: {resolved_start_date}")
        print(f"End date: {resolved_end_date}")
        print(f"Rows exported: {len(df)}")
        print(
            f"Distinct meters: "
            f"{df['meter_id'].nunique() if 'meter_id' in df.columns and not df.empty else 0}"
        )
        print(f"Columns: {list(df.columns)}")
        print(f"Output file: {output_path}")

        if df.empty:
            print("Warning: Export returned 0 rows. Check the date window or source data.")

    except SQLAlchemyError as e:
        print(f"SQL/database error during export: {e}")
        raise
    except Exception as e:
        print(f"Unexpected error during export: {e}")
        raise


def parse_args():
    parser = argparse.ArgumentParser(
        description="Export smart meter interval data from PostgreSQL."
    )
    parser.add_argument("--start-date", type=str, default=None)
    parser.add_argument("--end-date", type=str, default=None)
    parser.add_argument("--last-n-days", type=int, default=settings.EXPORT_LAST_N_DAYS)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--output-file", type=str, default=settings.OUTPUT_RAW_FILE)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    export_meter_data(
        start_date=args.start_date,
        end_date=args.end_date,
        last_n_days=args.last_n_days,
        limit=args.limit,
        output_file=args.output_file,
    )