"""Build the lab upload from the seven extracted UCI OULAD CSV files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

system = Path(__file__).resolve().parent
root = system.parent
raw = root / "Dataset" / "Raw"
tables = ["assessments", "courses", "studentAssessment", "studentInfo",
          "studentRegistration", "studentVle", "vle"]
files = [raw / (name + ".csv") for name in tables]
missing = [file.name for file in files if not file.is_file()]
if missing:
    raise SystemExit(f"Extract the UCI files into {raw}. Missing: {', '.join(missing)}")
archive = root / "Documents" / "CourseLens_Data.zip"
if archive.exists():
    raise SystemExit(f"{archive} already exists. Rename it first to build another copy.")
with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=2) as output:
    for file in files:
        output.write(file, "Raw/" + file.name)
    for file in [root / "Dataset" / "IT14_OULAD.csv", system / "evaluation.csv",
                 system / "association_rules.csv", system / "profiles.csv"]:
        output.write(file, "Checks/" + file.name)
    output.writestr("SOURCE.txt", "Open University Learning Analytics Dataset, Kuzilek, Hlosta and Zdrahal (2017). https://doi.org/10.24432/C5KK69")
print(archive)
