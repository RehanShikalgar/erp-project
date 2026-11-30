import io
from pathlib import Path

import pandas as pd

ALLOWED = {".csv", ".xlsx"}

MAX_ROWS = 50_000

class ReadError(Exception):
    pass

def read_table(filename: str, content: bytes) -> pd.DataFrame :
    ext = Path(filename).suffix.lower()

    if ext not in ALLOWED:
        raise ReadError("Unsupported File Type: {ext or 'none'}")

    try:
        if ext == ".csv":
            try:
                text = content.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = content.decode("latin-1")
            
            
            df = pd.read_csv(io.StringIO(text), sep=None, engine = "python", dtype=str, keep_default_na=False)

        else:
            df = pd.read_excel(io.BytesIO(content), dtype=str, keep_default_na=False)

    except exception as e:
        raise ReadError(f"Could not read {filename}: {e}") from e

    df.columns = [str(c).strip() for c in df.columns]
    df = df.apply(lambda col: col.str.strip())

    df = df[(df != "").any(axis=1)]

    if df.empty:
        raise ReadError(f"{filename} has no data rows")
    
    if len(df) > MAX_ROWS:
        raise ReadError(f"{filename} has more than {MAX_ROWS} rows")

    return df.reset_index(drop = True)