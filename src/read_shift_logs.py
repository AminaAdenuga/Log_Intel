from pathlib import Path


project_directory = Path(__file__).resolve().parent.parent


report_path = (
    project_directory
    / "data"
    / "synthetic"
    / "shift_logs.txt"
)

with open(report_path, "r", encoding="utf-8") as file:
    shift_logs = file.read()


print("INDUSTRIAL SHIFT LOGS")
print("=====================")

print(shift_logs)