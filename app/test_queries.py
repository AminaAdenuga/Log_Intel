from datetime import date

from app.queries import get_equipment_history


results = get_equipment_history(
    equipment_tag="CE5",
    start_date=date(2026, 11, 1),
    end_date=date(2026, 11, 30),
)


print("\nEQUIPMENT HISTORY")
print("=" * 50)

for row in results:
    print(row)