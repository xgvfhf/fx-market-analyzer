import sqlite3
from pathlib import Path
from typing import List
import pandas as pd

DB_PATH = Path("fx_market.db")
DATA_PATH = Path("data/eurofxref-hist.csv")


def create_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            pair TEXT NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume REAL
        );
        """
    )
    conn.commit()


def load_csv_to_db(conn: sqlite3.Connection, csv_path: Path) -> None:
    # Читаем оригинальный eurofxref-hist.csv от ECB
    df = pd.read_csv(csv_path)

    # В ECB файл колонка даты называется 'Date' → переименуем в 'date'
    if "Date" in df.columns:
        df = df.rename(columns={"Date": "date"})

    # Оставим только нужные валюты (можешь расширить список)
    # Базовая валюта у ECB = EUR, поэтому в колонках другие валюты:
    currencies_to_keep = ["USD", "GBP", "PLN", "NOK", "SEK", "JPY"]
    existing = [c for c in currencies_to_keep if c in df.columns]
    cols = ["date"] + existing
    df = df[cols]

    # Превращаем wide → long:
    # было: одна строка на дату, куча колонок валют
    # станет: много строк вида (date, pair, close)
    df_long = df.melt(
        id_vars=["date"],
        var_name="pair",
        value_name="close"
    )

    # Добавляем остальные поля, которые ждёт наша БД
    df_long["open"] = df_long["close"]
    df_long["high"] = df_long["close"]
    df_long["low"] = df_long["close"]
    df_long["volume"] = 0.0  # объёмы у ECB нет, ставим 0 или NaN

    # Порядок колонок как в schema
    df_long = df_long[["date", "pair", "open", "high", "low", "close", "volume"]]

    # Сохраняем в БД (перезаписываем таблицу)
    df_long.to_sql("fx_rates", conn, if_exists="replace", index=False)



def get_supported_pairs(conn: sqlite3.Connection) -> List[str]:
    cursor = conn.execute("SELECT DISTINCT pair FROM fx_rates ORDER BY pair;")
    return [row[0] for row in cursor.fetchall()]


def moving_average(conn: sqlite3.Connection, pair: str, window: int = 20) -> pd.DataFrame:
    query = """
        SELECT
            date,
            pair,
            close,
            AVG(close) OVER (
                PARTITION BY pair
                ORDER BY date
                ROWS BETWEEN ? PRECEDING AND CURRENT ROW
            ) AS ma_close
        FROM fx_rates
        WHERE pair = ?
        ORDER BY date;
    """
    # window-1, потому что текущая строка включена
    return pd.read_sql_query(query, conn, params=(window - 1, pair))


def rolling_volatility(conn: sqlite3.Connection, pair: str, window: int = 20) -> pd.DataFrame:
    # Для простоты – реализуем через pandas, но читаем данные из SQL
    query = """
        SELECT date, pair, close
        FROM fx_rates
        WHERE pair = ?
        ORDER BY date;
    """
    df = pd.read_sql_query(query, conn, params=(pair,))
    df["return"] = df["close"].pct_change()
    df["volatility"] = df["return"].rolling(window).std() * (252**0.5)  # годовая вола
    return df[["date", "pair", "volatility"]]


def top_movers_on_date(conn: sqlite3.Connection, target_date: str, limit: int = 5) -> pd.DataFrame:
    """
    Находит пары с максимальным дневным движением (high/low) за конкретную дату.
    """
    query = """
        SELECT
            pair,
            date,
            (high - low) / low AS intraday_move
        FROM fx_rates
        WHERE date = ?
        ORDER BY intraday_move DESC
        LIMIT ?;
    """
    return pd.read_sql_query(query, conn, params=(target_date, limit))


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"{DATA_PATH} not found. Put your FX CSV file into the data/ folder."
        )

    conn = create_connection(DB_PATH)
    init_schema(conn)
    load_csv_to_db(conn, DATA_PATH)

    print("Loaded FX data. Available pairs:")
    pairs = get_supported_pairs(conn)
    print(pairs)

    if pairs:
        sample_pair = pairs[0]
        print(f"\n20-day moving average for {sample_pair}:")
        ma_df = moving_average(conn, sample_pair, window=20)
        print(ma_df.tail())

        print(f"\nRolling volatility for {sample_pair}:")
        vol_df = rolling_volatility(conn, sample_pair, window=20)
        print(vol_df.tail())

    print("\nTop intraday movers on example date 2024-01-02:")
    movers_df = top_movers_on_date(conn, "2024-01-02", limit=5)
    print(movers_df)

    conn.close()


if __name__ == "__main__":
    main()
