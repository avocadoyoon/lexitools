# Extracts the age of acquisition (AoA) column from the folders.

import io
import re
import sys
from pathlib import Path
import pandas as pd


def clean_token(token):
    if pd.isna(token) or token is None:
        return pd.NA
    text = str(token).strip().strip('"\'')
    if not text:
        return pd.NA
    return text


def clean_participant_value(value):
    value = clean_token(value)
    if pd.isna(value):
        return pd.NA
    if str(value).upper() in {"NA", "N/A", "NONE"}:
        return pd.NA
    return str(value).strip()


def clean_age_value(value):
    value = clean_token(value)
    if pd.isna(value):
        return pd.NA
    text = str(value).strip()
    if not text or text.upper() in {"NA", "N/A", "NONE"}:
        return pd.NA
    text = text.replace("años", "").replace("año", "").strip()
    text = text.replace(" ", "")
    try:
        return int(float(text))
    except ValueError:
        return pd.NA


KNOWN_COLUMNS = {
    "id_participante", "Localidad", "Pais", "OtroPais",
    "L1", "L1-age", "L2", "L2-age", "L3", "L3-age", "L4", "L4-age",
    "L1-infancia", "L2-infancia", "L3-infancia", "L4-infancia",
    "L1-adultez", "L2-adultez", "L3-adultez", "L4-adultez",
    "NivelEspanolHablado-actual", "NivelEspanolLeido-actual",
    "NivelEspanolEscrito-actual", "NivelL2-actual", "NivelL3-actual",
}


def split_header_tokens(header_line):
    tokens = [clean_token(t) for t in re.split(r"\t+", header_line.strip())]
    out = []
    for token in tokens:
        if not token:
            continue
        parts = token.split()
        if len(parts) > 1 and all(part in KNOWN_COLUMNS for part in parts):
            out.extend(parts)
        else:
            out.append(token)

    fixed = []
    i = 0
    while i < len(out):
        if i + 1 < len(out) and out[i] == "L4-age" and out[i + 1] == "L4-age" and i >= 1 and out[i - 1] == "L3-age":
            fixed.append("L4")
            i += 1
            continue
        fixed.append(out[i])
        i += 1
    return fixed


def split_value_age_tokens(values):
    out = []
    for value in values:
        cleaned = clean_token(value)
        if pd.isna(cleaned):
            out.append(pd.NA)
            continue
        if " " in cleaned:
            left, right = cleaned.rsplit(" ", 1)
            if right.isdigit():
                out.extend([left, right])
                continue
        out.append(cleaned)
    return out


def read_participant_file(file_path):
    text = file_path.read_text(encoding="utf-8", errors="replace")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return pd.DataFrame()

    header = split_header_tokens(lines[0])
    row = [clean_token(value) for value in re.split(r"\t+", lines[1].strip())]
    if len(row) < len(header):
        row = split_value_age_tokens(row)

    if len(row) == len(header):
        return pd.DataFrame([row], columns=header)

    fallback_df = pd.read_csv(
        io.StringIO(text),
        sep=r"\t+",
        engine="python",
        encoding="utf-8",
        skipinitialspace=True,
    )
    fallback_df.columns = [clean_token(col) for col in fallback_df.columns]
    return fallback_df


folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("participa")
if not folder.exists():
    raise SystemExit(f"Folder not found: {folder!r}. Run `python3 aoa_ext.py participa` or set the correct folder path.")

all_data = []

columns_needed = [
    "id_participante",
    "L1", "L1-age",
    "L2", "L2-age",
    "L3", "L3-age",
    "L4", "L4-age",
    "L1-infancia", "L2-infancia", "L3-infancia", "L4-infancia",
    "L1-adultez", "L2-adultez", "L3-adultez", "L4-adultez",
]
age_columns = {"L1-age", "L2-age", "L3-age", "L4-age"}

participant_files = sorted(folder.glob("C*.txt")) + sorted(folder.glob("C*.tsv"))
if not participant_files:
    raise SystemExit(f"No participant files found in {folder!r}. Check the folder path and file extensions.")

for file in participant_files:
    try:
        df = read_participant_file(file)

        df.columns = [clean_token(col) for col in df.columns]
        for col in columns_needed:
            if col in df.columns:
                if col in age_columns:
                    df[col] = df[col].apply(clean_age_value)
                else:
                    df[col] = df[col].apply(clean_participant_value)

        available_cols = [col for col in columns_needed if col in df.columns]
        selected = df[available_cols].copy()

        for col in columns_needed:
            if col not in selected.columns:
                selected[col] = pd.NA

        selected = selected[columns_needed]
        selected["file_id"] = file.stem
        all_data.append(selected)

    except Exception as e:
        print(f"Error in {file.name}: {e}")

final_df = pd.concat(all_data, ignore_index=True)
output_file = "AoA_extracted_clean.csv"
final_df.to_csv(output_file, index=False, na_rep="NA", encoding="utf-8-sig")
print(f"Saved {len(final_df)} participants to {output_file}")
