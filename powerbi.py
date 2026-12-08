"""Export SQL aggregates into the portable Power BI import model."""

from base64 import b64encode
import json
from pathlib import Path
import zlib


MODEL = Path(__file__).resolve().parent / "USBank.SemanticModel/model.bim"


def import_table(name, columns, rows):
    payload = json.dumps(rows, separators=(",", ":")).encode("utf-8")
    compressor = zlib.compressobj(level=9, wbits=-zlib.MAX_WBITS)
    encoded = b64encode(compressor.compress(payload) + compressor.flush()).decode("ascii")
    names = json.dumps([column["name"] for column in columns])
    m_names = "{" + names[1:-1] + "}"
    types = ", ".join(
        f'{{"{column["name"]}", {"type text" if column["dataType"] == "string" else "Int64.Type"}}}'
        for column in columns
    )
    expression = [
        "let",
        f'    Rows = Json.Document(Binary.Decompress(Binary.FromText("{encoded}", BinaryEncoding.Base64), Compression.Deflate)),',
        f"    Data = Table.FromRows(Rows, {m_names}),",
        f'    Typed = Table.TransformColumnTypes(Data, {{{types}}}, "en-US")',
        "in",
        "    Typed",
    ]
    return {
        "name": name,
        "columns": columns,
        "partitions": [{"name": name, "mode": "import",
                        "source": {"type": "m", "expression": expression}}],
    }


def make_columns(text_names, number_names):
    return [
        {"name": name, "dataType": data_type, "sourceColumn": name, "summarizeBy": "none"}
        for names, data_type in ((text_names, "string"), (number_names, "int64"))
        for name in names
    ]


def measure(name, expression, number_format):
    return {"name": name, "expression": expression, "formatString": number_format}


def export_model(records, quality):
    banking = import_table("Banking", make_columns(
        ("Quarter", "State", "Asset Band"),
        ("Institution Count", "Assets Thousands", "Deposits Thousands"),
    ), records)
    banking["measures"] = [
        measure("Reporting Quarter",
                "CALCULATE(MAX('Banking'[Quarter]), ALLSELECTED('Banking'[State]))", ""),
        measure("Institutions",
                "VAR Period = [Reporting Quarter] RETURN "
                "CALCULATE(SUM('Banking'[Institution Count]), KEEPFILTERS('Banking'[Quarter] = Period))",
                "#,0"),
        measure("Assets USD Billions",
                "VAR Period = [Reporting Quarter] RETURN "
                "CALCULATE(SUM('Banking'[Assets Thousands]), KEEPFILTERS('Banking'[Quarter] = Period)) / 1000000",
                '"$"#,0.0'),
        measure("Deposits USD Billions",
                "VAR Period = [Reporting Quarter] RETURN "
                "CALCULATE(SUM('Banking'[Deposits Thousands]), KEEPFILTERS('Banking'[Quarter] = Period)) / 1000000",
                '"$"#,0.0'),
        measure("Deposits to Assets", "DIVIDE([Deposits USD Billions], [Assets USD Billions])", "0.0%"),
    ]
    quality_names = ("Imported Filings", "Invalid Filings", "Duplicate Filings", "Retained Filings")
    audit = import_table("Quality", make_columns((), quality_names), [quality])
    model = {
        "name": "USBank", "compatibilityLevel": 1600,
        "model": {
            "culture": "en-US", "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-US", "tables": [banking, audit],
        },
    }
    MODEL.parent.mkdir(exist_ok=True)
    MODEL.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
