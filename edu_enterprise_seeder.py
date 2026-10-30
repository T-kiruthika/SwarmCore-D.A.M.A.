import os
import pandas as pd
import sqlite3
import random
from datetime import date
import calendar

def get_month_days(year, month, current_date):
    """Generates days for a month, marking Sundays as Holidays and future days (after today) as blank."""
    num_days = calendar.monthrange(year, month)[1]
    days = []
    for day in range(1, num_days + 1):
        d = date(year, month, day)
        col_name = d.strftime("%d-%b")

        if d.weekday() == 6:
            status = 'Holiday'
        elif d > current_date:
            status = ''
        else:
            status = 'P' if random.random() < 0.85 else 'A'

        days.append({'date_obj': d, 'col_name': col_name, 'status': status})
    return days

def get_dynamic_semester_months(anchor_date):
    """Dynamically builds a 4-month semester window around the real system date (2 past, current, 1 future)."""
    months_list = []
    offsets = [-2, -1, 0, 1]
    for idx, off in enumerate(offsets, start=1):
        m = anchor_date.month + off
        y = anchor_date.year
        if m <= 0:
            m += 12
            y -= 1
        elif m > 12:
            m -= 12
            y += 1
        m_name = calendar.month_name[m]
        months_list.append({"name": f"{idx}_{m_name}", "year": y, "month": m})
    return months_list

def create_multi_sheet_infrastructure(entities_per_dept=40):
    """
    Real-Time Enterprise Seeder:
    Uses actual system date (date.today()) so past dates and future dates match the live calendar!
    """
    real_today = date.today()
    print(f"[Seeder] Initializing Real-Time Enterprise Infrastructure (System Date: {real_today.strftime('%d-%b-%Y')})...")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    print("   -> Forging Universal Request Database (EDU_leave_requests.db)...")
    edu_db_path = os.path.join(data_dir, "EDU_leave_requests.db")

    if os.path.exists(edu_db_path):
        try:
            os.remove(edu_db_path)
        except:
            pass

    conn = sqlite3.connect(edu_db_path)
    conn.execute('''CREATE TABLE universal_requests (
            request_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id VARCHAR(50),
            student_name VARCHAR(100),
            domain VARCHAR(50),
            department VARCHAR(50),
            dates_requested VARCHAR(100),
            reason TEXT,
            request_reason TEXT,
            metadata TEXT,
            status VARCHAR(20) DEFAULT 'Pending Audit',
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
    conn.commit()
    conn.close()

    departments = ["Civil", "Mechanical", "Computer_Science", "AI_DS", "ECE"]
    months = get_dynamic_semester_months(real_today)
    print(f"   -> Active Semester Sheets: {[m['name'] for m in months]}")

    student_counter = 16

    for dept in departments:
        file_path = os.path.join(data_dir, f"EDU_Attendance_{dept}.xlsx")
        writer = pd.ExcelWriter(file_path, engine='openpyxl')

        summary_data = []
        students = []

        for _ in range(entities_per_dept):
            student_id = f"2026EDU{student_counter:04d}"
            students.append({
                "Roll_Number": student_id,
                "Student_Name": f"Student_{student_counter}",
                "Department": dept,
                "Contact_Number": f"919876543{student_counter:03d}"
            })
            student_counter += 1

        for m in months:
            month_days = get_month_days(m['year'], m['month'], real_today)
            month_sheet_data = []

            for i, student in enumerate(students):
                row = student.copy()
                working_days = 0
                attended = 0
                is_struggling = (i % 4 == 0)

                for day in month_days:
                    status = day['status']
                    if status in ['P', 'A']:
                        status = 'P' if random.random() < (0.45 if is_struggling else 0.90) else 'A'

                    row[day['col_name']] = status

                    if status not in ['Holiday', '', None]:
                        working_days += 1
                        if status == 'P':
                            attended += 1

                row['Monthly_Working_Days'] = working_days
                row['Monthly_Attended'] = attended
                row['Monthly_Percentage'] = round((attended / working_days * 100), 2) if working_days > 0 else 0

                month_sheet_data.append(row)

                if len(summary_data) <= i:
                    summary_data.append(student.copy())
                    summary_data[i]['Total_Working_Days'] = 0
                    summary_data[i]['Total_Attended'] = 0

                summary_data[i]['Total_Working_Days'] += working_days
                summary_data[i]['Total_Attended'] += attended

            df_month = pd.DataFrame(month_sheet_data)
            df_month.to_excel(writer, sheet_name=m['name'], index=False)

        for row in summary_data:
            t_working = row['Total_Working_Days']
            t_attended = row['Total_Attended']
            row['Semester_Percentage'] = round((t_attended / t_working * 100), 2) if t_working > 0 else 0
            row['Academic_Standing'] = "Pending Audit"

        df_summary = pd.DataFrame(summary_data)
        df_summary.to_excel(writer, sheet_name="Semester_Summary", index=False)
        writer.close()

    cache_dir = os.path.join(base_dir, "system_cache")
    if os.path.exists(cache_dir):
        for f in os.listdir(cache_dir):
            if f.endswith("_schema_cache.json"):
                try:
                    os.remove(os.path.join(cache_dir, f))
                except:
                    pass

    print("[Seeder] Real-Time 1,000-Row Infrastructure synchronized with Gateway.")

if __name__ == "__main__":
    create_multi_sheet_infrastructure()
