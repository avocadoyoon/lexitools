"""
merge_tsv.py
------------
Merges all TSV files in a folder into one clean CSV and Excel file.

USAGE:
    python merge_tsv.py --input /path/to/tsvs
    python merge_tsv.py --input /path/to/tsvs --output results
"""

import os
import glob
import argparse
import pandas as pd


def clean_fields(fields):
    return [f.strip() for f in fields if f.strip() != ""]


def parse_tsv(filepath):
    with open(filepath, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    if len(lines) < 2:
        print("  [SKIP] %s — no data rows found." % os.path.basename(filepath))
        return None

    headers = clean_fields(lines[0].rstrip("\n").split("\t"))

    records = []
    for line_num, line in enumerate(lines[1:], start=2):
        raw = line.rstrip("\n").split("\t")
        values = clean_fields(raw)

        if not any(values):
            continue

        if len(values) != len(headers):
            print("  [WARN] %s line %d: expected %d values, got %d." % (
                os.path.basename(filepath), line_num, len(headers), len(values)))
            values = values[:len(headers)] + [""] * max(0, len(headers) - len(values))

        records.append(dict(zip(headers, values)))

    if not records:
        print("  [SKIP] %s — all data rows were empty." % os.path.basename(filepath))
        return None

    df = pd.DataFrame(records)
    df.insert(0, "_source_file", os.path.basename(filepath))
    return df


def main():
    parser = argparse.ArgumentParser(description="Merge TSV participant files into CSV/Excel.")
    parser.add_argument("--input",  default=".", help="Folder containing .tsv files")
    parser.add_argument("--output", default="merged_participants", help="Output filename without extension")
    args = parser.parse_args()

    tsv_files = sorted(glob.glob(os.path.join(args.input, "*.tsv")))

    if not tsv_files:
        print("No .tsv files found in '%s'. Check the --input path." % args.input)
        return

    print("Found %d TSV file(s) in '%s'\n" % (len(tsv_files), args.input))

    frames = []
    for filepath in tsv_files:
        print("  Processing: %s" % os.path.basename(filepath))
        df = parse_tsv(filepath)
        if df is not None:
            frames.append(df)

    if not frames:
        print("\nNo valid data found. Nothing to export.")
        return

    merged = pd.concat(frames, ignore_index=True)
    merged.replace("", pd.NA, inplace=True)

    print("\nMerged %d file(s) -> %d total rows, %d columns." % (len(frames), len(merged), len(merged.columns)))
    print("Columns: %s\n" % list(merged.columns))

    csv_path = args.output + ".csv"
    merged.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print("Saved CSV  -> %s" % csv_path)

    xlsx_path = args.output + ".xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        merged.to_excel(writer, index=False, sheet_name="Participantes")
        ws = writer.sheets["Participantes"]
        for col in ws.columns:
            max_len = max((len(str(cell.value)) if cell.value is not None else 0) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 40)
        ws.freeze_panes = "A2"

    print("Saved XLSX -> %s" % xlsx_path)
    print("\nDone!")


if __name__ == "__main__":
    main()
