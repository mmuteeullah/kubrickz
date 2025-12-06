"""Excel file parser for pod and node data."""

from typing import Union, BinaryIO

import pandas as pd

from ..models.pod import Pod
from ..models.node import Node
from .validators import validate_pod_data, validate_node_data


def parse_excel(
    file: Union[str, BinaryIO],
    data_type: str = "pods",
    sheet_name: Union[str, int] = 0
) -> tuple[list, list[str]]:
    """Parse Excel file into pods or nodes.

    Args:
        file: File path or file-like object
        data_type: "pods" or "nodes"
        sheet_name: Sheet name or index (default: first sheet)

    Returns:
        Tuple of (parsed_objects, error_messages)
    """
    try:
        df = pd.read_excel(file, sheet_name=sheet_name)
    except Exception as e:
        return [], [f"Failed to parse Excel file: {str(e)}"]

    return _parse_dataframe(df, data_type)


def _parse_dataframe(df: pd.DataFrame, data_type: str) -> tuple[list, list[str]]:
    """Parse a DataFrame into pods or nodes."""
    objects = []
    errors = []

    # Normalize column names
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    for idx, row in df.iterrows():
        row_data = row.to_dict()
        # Replace NaN with None
        row_data = {k: (None if pd.isna(v) else v) for k, v in row_data.items()}

        try:
            if data_type == "pods":
                validation_errors = validate_pod_data(row_data)
                if validation_errors:
                    errors.extend([f"Row {idx + 2}: {e}" for e in validation_errors])
                    continue

                pod = Pod.from_dict(row_data)
                objects.append(pod)

            elif data_type == "nodes":
                validation_errors = validate_node_data(row_data)
                if validation_errors:
                    errors.extend([f"Row {idx + 2}: {e}" for e in validation_errors])
                    continue

                node = Node.from_dict(row_data)
                objects.append(node)

        except Exception as e:
            errors.append(f"Row {idx + 2}: {str(e)}")

    return objects, errors


def get_sheet_names(file: Union[str, BinaryIO]) -> list[str]:
    """Get list of sheet names from Excel file."""
    try:
        xl = pd.ExcelFile(file)
        return xl.sheet_names
    except Exception:
        return []
