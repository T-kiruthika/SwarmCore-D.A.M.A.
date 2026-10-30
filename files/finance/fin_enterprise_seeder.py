import os
import pandas as pd

def create_finance_ledger():
    print("[Seeder] Initializing SwarmCore Corporate Finance Ledger...")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    file_path = os.path.join(data_dir, "FIN_Ledger.xlsx")

    clients = [
        {"Client_ID": "CORP8801", "Company_Name": "Stark Industries", "Credit_Score": 750, "Current_Debt": 100000, "Interest_Rate": 8.5, "Loan_Status": "Approved"},
        {"Client_ID": "CORP8802", "Company_Name": "Quantum Logistics", "Credit_Score": 810, "Current_Debt": 50000, "Interest_Rate": 7.2, "Loan_Status": "Approved"},
        {"Client_ID": "CORP8803", "Company_Name": "Nexus Healthcare", "Credit_Score": 550, "Current_Debt": 350000, "Interest_Rate": 9.0, "Loan_Status": "Approved"},
        {"Client_ID": "CORP8804", "Company_Name": "CyberDyne", "Credit_Score": 790, "Current_Debt": 22000, "Interest_Rate": 6.8, "Loan_Status": "Approved"},
        {"Client_ID": "CORP8805", "Company_Name": "Wayne Enterprises", "Credit_Score": 720, "Current_Debt": 85000, "Interest_Rate": 8.0, "Loan_Status": "Approved"}
    ]

    df = pd.DataFrame(clients)
    df.to_excel(file_path, index=False, sheet_name="Commercial_Loans")
    print(f"[Seeder] Success! Generated deterministic ledger at {file_path}")
    print(" Columns: Client_ID, Company_Name, Credit_Score, Current_Debt, Interest_Rate, Loan_Status")

if __name__ == "__main__":
    create_finance_ledger()
