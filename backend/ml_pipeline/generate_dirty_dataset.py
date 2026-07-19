"""Create 50 deliberately dirty student rows in four downloadable formats."""

from pathlib import Path
import shutil

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PUBLIC_DIR = BASE_DIR.parents[1] / "public"

DIRTY_ROWS = [
    {"Student Name": "Aarav", "Study Hours": 4, "Attendance %": 85, "Previous Score": 72, "Sleep Hours": 7, "Assignments": 8},
    {"Student Name": "Diya", "Study Hours": "", "Attendance %": 92, "Previous Score": 81, "Sleep Hours": 8, "Assignments": 11},
    {"Student Name": "Kabir", "Study Hours": "five", "Attendance %": 76, "Previous Score": 65, "Sleep Hours": 6, "Assignments": 7},
    {"Student Name": "Meera", "Study Hours": 3, "Attendance %": 125, "Previous Score": 58, "Sleep Hours": 7, "Assignments": 6},
    {"Student Name": "Ishaan", "Study Hours": -2, "Attendance %": 68, "Previous Score": 54, "Sleep Hours": 5, "Assignments": 4},
    {"Student Name": "Anaya", "Study Hours": 6, "Attendance %": "absent", "Previous Score": 78, "Sleep Hours": 8, "Assignments": 12},
    {"Student Name": "Rohan", "Study Hours": 7, "Attendance %": 95, "Previous Score": 150, "Sleep Hours": 7, "Assignments": 14},
    {"Student Name": "Sara", "Study Hours": 2.5, "Attendance %": 72, "Previous Score": "", "Sleep Hours": "N/A", "Assignments": 5},
    {"Student Name": "Vivaan", "Study Hours": 5, "Attendance %": 88, "Previous Score": 74, "Sleep Hours": 20, "Assignments": 10},
    {"Student Name": "Myra", "Study Hours": None, "Attendance %": None, "Previous Score": 69, "Sleep Hours": 6.5, "Assignments": 30},
    {"Student Name": "Arjun", "Study Hours": 16, "Attendance %": 100, "Previous Score": 90, "Sleep Hours": 9, "Assignments": 18},
    {"Student Name": "Kiara", "Study Hours": " 4.5 ", "Attendance %": "82", "Previous Score": "70", "Sleep Hours": 7, "Assignments": "9"},
]


def build_50_rows() -> list[dict]:
    """Extend the hand-written examples with deterministic dirty records."""
    rows = list(DIRTY_ROWS)
    names = [
        "Aditya", "Aisha", "Dev", "Fatima", "Gaurav", "Ira", "Jai", "Kavya",
        "Laksh", "Nisha", "Om", "Pooja", "Reyansh", "Saanvi", "Tanvi", "Veer",
    ]

    for index in range(12, 50):
        number = index + 1
        row = {
            "Student Name": f"{names[index % len(names)]} {number}",
            "Study Hours": round(1.5 + (index % 13) * 0.55, 1),
            "Attendance %": 58 + (index * 3) % 43,
            "Previous Score": 42 + (index * 4) % 55,
            "Sleep Hours": round(5 + (index % 8) * 0.5, 1),
            "Assignments": 2 + (index * 2) % 17,
        }

        # Add different kinds of dirt: blanks, text, and impossible ranges.
        if number % 7 == 0:
            row["Study Hours"] = ""
        if number % 9 == 0:
            row["Attendance %"] = "unknown"
        if number % 10 == 0:
            row["Previous Score"] = 145
        if number % 11 == 0:
            row["Sleep Hours"] = -3
        if number % 13 == 0:
            row["Assignments"] = None
        if number % 17 == 0:
            row["Study Hours"] = "not recorded"
        rows.append(row)

    return rows


def generate() -> list[Path]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

    frame = pd.DataFrame(build_50_rows())
    excel_path = DATA_DIR / "dirty_students.xlsx"
    csv_path = DATA_DIR / "dirty_students.csv"
    json_path = DATA_DIR / "dirty_students.json"
    tsv_path = DATA_DIR / "dirty_students.tsv"

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        frame.to_excel(writer, sheet_name="Dirty Student Data", index=False)
        worksheet = writer.book["Dirty Student Data"]
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        for column in worksheet.columns:
            worksheet.column_dimensions[column[0].column_letter].width = 22

    frame.to_csv(csv_path, index=False)
    frame.to_json(json_path, orient="records", indent=2)
    frame.to_csv(tsv_path, index=False, sep="\t")

    generated = [excel_path, csv_path, json_path, tsv_path]
    for path in generated:
        shutil.copyfile(path, PUBLIC_DIR / path.name)
    return generated


if __name__ == "__main__":
    generated_files = generate()
    print("Created 50-row dirty datasets:")
    for generated_file in generated_files:
        print(f"- {generated_file}")
