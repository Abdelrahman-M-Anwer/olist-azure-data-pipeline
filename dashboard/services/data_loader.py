from concurrent.futures import ThreadPoolExecutor
from typing import Tuple, Dict, List
import pandas as pd
import streamlit as st
from deltalake import DeltaTable

from config.settings import (
    DATA_SOURCE_MODE,
    STORAGE_ACCOUNT,
    STORAGE_ACCOUNT_KEY,
    STORAGE_SAS_TOKEN,
    BRONZE_STREAM_PATH,
    GOLD_BASE_URI,
    LOCAL_SNAPSHOT_DIR,
)


def _get_adls_storage_options() -> Dict[str, str]:
    options = {"account_name": STORAGE_ACCOUNT}
    if STORAGE_ACCOUNT_KEY:
        options["account_key"] = STORAGE_ACCOUNT_KEY
    elif STORAGE_SAS_TOKEN:
        options["sas_token"] = STORAGE_SAS_TOKEN.lstrip("?")
    else:
        options["use_azure_cli"] = "true"
    return options


def _read_local_table(layer: str, table_name: str) -> pd.DataFrame:
    base = LOCAL_SNAPSHOT_DIR / layer
    parquet_file = base / f"{table_name}.parquet"
    delta_dir = base / table_name

    if parquet_file.exists():
        return pd.read_parquet(parquet_file)
    if delta_dir.exists() and (delta_dir / "_delta_log").exists():
        return DeltaTable(str(delta_dir)).to_pandas()
    raise FileNotFoundError(
        f"Local snapshot not found at '{parquet_file}' or '{delta_dir}'."
    )


def read_delta_or_fallback(
    uri: str, layer: str, table_name: str
) -> Tuple[pd.DataFrame, str]:
    if DATA_SOURCE_MODE == "local":
        df = _read_local_table(layer, table_name)
        return df, "Local Snapshot"

    try:
        storage_opts = _get_adls_storage_options()
        dt = DeltaTable(uri, storage_options=storage_opts)
        return dt.to_pandas(), "ADLS Gen2 (Live Delta)"
    except Exception as adls_err:
        try:
            df = _read_local_table(layer, table_name)
            return df, "Local Snapshot Fallback"
        except FileNotFoundError:
            raise RuntimeError(
                f"Unable to read '{table_name}' from ADLS Gen2. Detail: {adls_err}"
            )


def load_bronze_orders_stream() -> Tuple[pd.DataFrame, str]:
    """Un-cached live read of Bronze orders_stream."""
    return read_delta_or_fallback(BRONZE_STREAM_PATH, "bronze", "orders_stream")


@st.cache_data(ttl=86400, persist="disk", show_spinner=False)
def load_gold_table(table_name: str) -> Tuple[pd.DataFrame, str]:
    """Disk-persisted cache for Gold tables: instant load after first fetch."""
    uri = f"{GOLD_BASE_URI}/{table_name}"
    return read_delta_or_fallback(uri, "gold", table_name)


def preload_gold_tables(table_names: List[str]) -> Dict[str, pd.DataFrame]:
    """Fetch multiple Gold tables concurrently using threads."""
    results: Dict[str, pd.DataFrame] = {}
    with ThreadPoolExecutor(max_workers=6) as executor:
        future_map = {executor.submit(load_gold_table, name): name for name in table_names}
        for future in future_map:
            name = future_map[future]
            df, _ = future.result()
            results[name] = df
    return results