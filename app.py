import os
import json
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


# ✅ Custom JSON encoder — catches ANY Timestamp/date/numpy type that slips through
class SafeJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        # pandas Timestamp or Python datetime
        if isinstance(obj, (pd.Timestamp,)):
            return obj.strftime("%Y-%m-%d") if not pd.isnull(obj) else None
        # Python date / datetime
        import datetime
        if isinstance(obj, (datetime.date, datetime.datetime)):
            return obj.isoformat()
        # numpy integers (e.g. int64, int32)
        if isinstance(obj, np.integer):
            return int(obj)
        # numpy floats
        if isinstance(obj, np.floating):
            return None if np.isnan(obj) or np.isinf(obj) else float(obj)
        # numpy booleans
        if isinstance(obj, np.bool_):
            return bool(obj)
        # numpy arrays (just in case)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


def clean_dataframe(df):
    """Cleans a DataFrame so it can be safely converted to JSON."""

    # Fix 1 — Convert all datetime64 columns to string
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d").where(df[col].notna(), None)

    # Fix 2 — Also check object columns for hidden Timestamps
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].apply(
                lambda v: v.strftime("%Y-%m-%d") if isinstance(v, pd.Timestamp) else v
            )

    # Fix 3 — Replace NaN, NaT, inf with None
    df = df.replace({np.nan: None, np.inf: None, -np.inf: None})

    return df


def clean_rows(df):
    """Converts DataFrame to a list of clean dicts (row by row)."""
    rows = []
    for record in df.to_dict(orient="records"):
        clean = {}
        for k, v in record.items():
            if v is None:
                clean[k] = None
            elif isinstance(v, pd.Timestamp):
                clean[k] = None if pd.isnull(v) else v.strftime("%Y-%m-%d")
            elif isinstance(v, float) and (np.isnan(v) or np.isinf(v)):
                clean[k] = None
            else:
                clean[k] = v
        rows.append(clean)
    return rows


@app.route("/api/get-data", methods=["GET"])
def get_data():
    try:
        # ✅ Read all 3 Excel files
        df1 = pd.read_excel(EXCEL_FILE_1)
        df2 = pd.read_excel(EXCEL_FILE_2)
        df3 = pd.read_excel(EXCEL_FILE_3)

        # ✅ Merge all 3 into one table
        merged_df = pd.concat([df1, df2, df3], ignore_index=True)

        # ✅ Clean the merged DataFrame
        merged_df = clean_dataframe(merged_df)

        # ✅ Convert to clean row dicts
        rows = clean_rows(merged_df)

        result = {
            "columns": list(merged_df.columns),
            "rows":    rows,
            "total":   len(rows),
            "source_counts": {
                "file_1": len(df1),
                "file_2": len(df2),
                "file_3": len(df3),
            }
        }

        # ✅ SafeJSONEncoder handles any remaining Timestamp/numpy types
        return Response(json.dumps(result, cls=SafeJSONEncoder), mimetype="application/json")

    except FileNotFoundError as e:
        return Response(json.dumps({"error": f"Excel file not found: {str(e)}"}), mimetype="application/json", status=404)

    except Exception as e:
        return Response(json.dumps({"error": str(e)}), mimetype="application/json", status=500)


if __name__ == "__main__":
    print("Server started at http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)