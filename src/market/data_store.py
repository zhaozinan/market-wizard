"""SQLite OHLCV storage and yfinance data ingestion."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Optional

import pandas as pd

DEFAULT_DB_PATH = Path(__file__).parent.parent.parent / "data" / "market" / "market_data.db"


class MarketDataStore:
    """Stores and queries OHLCV time series in a local SQLite database."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ohlcv (
                    symbol TEXT NOT NULL,
                    interval TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    PRIMARY KEY (symbol, interval, timestamp)
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_ohlcv_lookup
                ON ohlcv (symbol, interval, timestamp)
                """
            )

    def ingest_yfinance(
        self,
        symbol: str,
        period: str = "1y",
        interval: str = "1d",
    ) -> dict[str, Any]:
        """Fetch historical OHLCV from yfinance and upsert into SQLite."""
        try:
            import yfinance as yf
        except ImportError as exc:
            raise RuntimeError("yfinance is not installed. Run: pip install yfinance") from exc

        norm_symbol = symbol.strip().upper()
        df = yf.download(
            norm_symbol,
            period=period,
            interval=interval,
            auto_adjust=False,
            progress=False,
        )
        if df is None or df.empty:
            raise ValueError(f"No data returned from yfinance for {norm_symbol} (period={period}, interval={interval}).")

        # Handle MultiIndex columns returned by newer yfinance versions
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        required = ["Open", "High", "Low", "Close", "Volume"]
        missing = [col for col in required if col not in df.columns]
        if missing:
            raise ValueError(f"Missing expected OHLCV columns from yfinance: {missing}")

        clean = df[required].dropna(subset=["Open", "High", "Low", "Close"]).copy()
        clean["Volume"] = clean["Volume"].fillna(0.0)
        if clean.empty:
            raise ValueError(f"All OHLCV rows were NaN for {norm_symbol}.")

        rows = []
        for ts, row in clean.iterrows():
            ts_str = pd.Timestamp(ts).tz_localize(None).isoformat()
            rows.append(
                (
                    norm_symbol,
                    interval,
                    ts_str,
                    float(row["Open"]),
                    float(row["High"]),
                    float(row["Low"]),
                    float(row["Close"]),
                    float(row["Volume"]),
                )
            )

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO ohlcv
                    (symbol, interval, timestamp, open, high, low, close, volume)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

        return {
            "status": "success",
            "symbol": norm_symbol,
            "interval": interval,
            "period": period,
            "rows_ingested": len(rows),
            "start_date": rows[0][2],
            "end_date": rows[-1][2],
            "latest_close": rows[-1][6],
            "db_path": str(self.db_path),
        }

    def load_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start: Optional[str] = None,
        end: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> pd.DataFrame:
        """Load OHLCV DataFrame indexed by DatetimeIndex for analysis/charting."""
        norm_symbol = symbol.strip().upper()
        clauses = ["symbol = ?", "interval = ?"]
        params: list[Any] = [norm_symbol, interval]

        if start:
            clauses.append("timestamp >= ?")
            params.append(start)
        if end:
            clauses.append("timestamp <= ?")
            params.append(end)

        where_sql = " AND ".join(clauses)
        if limit and limit > 0:
            sql = f"""
                SELECT timestamp, open, high, low, close, volume
                FROM (
                    SELECT timestamp, open, high, low, close, volume
                    FROM ohlcv
                    WHERE {where_sql}
                    ORDER BY timestamp DESC
                    LIMIT ?
                )
                ORDER BY timestamp ASC
            """
            params.append(limit)
        else:
            sql = f"""
                SELECT timestamp, open, high, low, close, volume
                FROM ohlcv
                WHERE {where_sql}
                ORDER BY timestamp ASC
            """

        with self._connect() as conn:
            df = pd.read_sql_query(sql, conn, params=params)

        if df.empty:
            raise ValueError(
                f"No cached data for {norm_symbol} (interval={interval}). Run ingest first."
            )

        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp")
        df.columns = ["Open", "High", "Low", "Close", "Volume"]
        return df
