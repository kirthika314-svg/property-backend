import os
import json
import datetime
import numpy as np
import pandas as pd
from flask import Flask, Response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

EXCEL_FILE_1 = os.path.join(BASE_DIR, "foreclosure_report_2026-06-18.xlsx")
EXCEL_FILE_2 = os.path.join(BASE_DIR, "Baanknet_listing 2026-06-23.xlsx")
EXCEL_FILE_3 = os.path.join(BASE_DIR, "foreclosure_report_2026-06-23.xlsx")


class SafeJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, pd.Timestamp):
            return obj.strftime("%Y-%m-%d") if not pd.isnull(obj) else None

        if isinstance(obj, (datetime.date, datetime.datetime)):
            return obj.isoformat()

        if isinstance(obj, np.integer):
            return int(obj)

        if isinstance(obj, np.floating):
            return None if np.isnan(obj) or np.isinf(obj) else float(obj)

        if isinstance(obj, np.bool_):
            return bool(obj)

        if isinstance(obj, np.ndarray):
            return obj.tolist()

        return super().default(obj)


def clean_dataframe(df):
    for col in df.columns:

        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = (
                df[col]
                .dt.strftime("%Y-%m-%d")
                .where(df[col].notna(), None)
            )

        elif df[col].dtype == object:
            df[col] = df[col].apply(
                lambda v: (
                    v.strftime("%Y-%m-%d")
                    if isinstance(v, pd.Timestamp)
                    else v
                )
            )

    df = df.replace({
        np.nan: None,
        np.inf: None,
        -np.inf: None
    })

    return df


def clean_rows(df):
    rows = []

    for record in df.to_dict(orient="records"):
        clean = {}

        for k, v in record.items():

            if v is None:
                clean[k] = None

            elif isinstance(v, pd.Timestamp):
                clean[k] = (
                    None
                    if pd.isnull(v)
                    else v.strftime("%Y-%m-%d")
                )

            elif isinstance(v, float) and (
                np.isnan(v) or np.isinf(v)
            ):
                clean[k] = None

            else:
                clean[k] = v

        rows.append(clean)

    return rows


# ====================================================
# LOAD EXCEL FILES ONLY ONCE AT SERVER STARTUP
# ====================================================

print("Loading Excel files...")

df1 = pd.read_excel(EXCEL_FILE_1)
df2 = pd.read_excel(EXCEL_FILE_2)
df3 = pd.read_excel(EXCEL_FILE_3)

merged_df = pd.concat(
    [df1, df2, df3],
    ignore_index=True
)

merged_df = clean_dataframe(merged_df)

ROWS = clean_rows(merged_df)

RESULT = {
    "columns": list(merged_df.columns),
    "rows": ROWS,
    "total": len(ROWS),
    "source_counts": {
        "file_1": len(df1),
        "file_2": len(df2),
        "file_3": len(df3)
    }
}

print(f"Loaded {len(ROWS)} records successfully")


# ====================================================
# API
# ====================================================

@app.route("/", methods=["GET"])
def home():
    return {
        "status": "running",
        "endpoint": "/api/get-data",
        "records": len(ROWS)
    }


@app.route("/api/get-data", methods=["GET"])
def get_data():
    return Response(
        json.dumps(RESULT, cls=SafeJSONEncoder),
        mimetype="application/json"
    )


if __name__ == "__main__":
    print("Server started at http://localhost:5000")
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
