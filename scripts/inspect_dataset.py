
import json
import csv
from pathlib import Path

DATA_FOLDER = Path("data/raw")


def inspect_files():
    files = list(DATA_FOLDER.rglob("*"))

    print("\n========== DATASET FILES ==========\n")

    for file in files:
        if not file.is_file():
            continue

        print(f"\nFile: {file.name}")
        print(f"Size: {file.stat().st_size / 1024:.2f} KB")

        if file.suffix.lower() == ".csv":
            with open(file, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)

                print("Total records:", len(rows))
                print("Columns:", reader.fieldnames)
                print("First record:", rows[0] if rows else "Empty")

        elif file.suffix.lower() == ".json":
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data, list):
                print("Total records:", len(data))
                print("First record:", data[0] if data else "Empty list")

            elif isinstance(data, dict):
                print("Top-level keys:", list(data.keys()))
                print("Sample:", str(data)[:1000])

            else:
                print("Data type:", type(data).__name__)

        elif file.suffix.lower() == ".md":
            print("README preview:")
            print(file.read_text(encoding="utf-8")[:2000])


if __name__ == "__main__":
    inspect_files()
    
