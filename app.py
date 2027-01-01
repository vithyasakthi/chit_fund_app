import datetime
import json
import os
import pandas as pd
import streamlit as st

def generate_pdf_download_link(html):
    b64 = base64.b64encode(html.encode("utf-8")).decode("utf-8")
    return f'<a href="data:application/pdf;base64,{b64}" download="invoice.pdf">Download PDF</a>'

DATA_FILE = "customers.json"

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def generate_invoice_no(customer_data):
    all_transactions = []
    for customer in customer_data.values():
        all_transactions.extend(customer.get("transactions", []))
    
    max_num = 0
    for customer_id, customer in customer_data.items():
        for txn in customer.get("transactions", []):
            if "invoice_no" in txn and txn["invoice_no"].startswith("INV-"):
                try:
                    num = int(txn["invoice_no"].split("-")[1])
                    if num > max_num:
                        max_num = num
                except ValueError:
                    passen
    return f"INV-{max_num + 1:03d}"

def main():
    st.title("Sakthi Chits Fund Management")
    customer_data = load_data()
    
    if "view_state" not in st.session_state:
        st.session_state.view_state = "menu"
    if "selected_customer" not in st.session_state:
        st.session_state.selected_customer = None

    if st.session_state.view_state == "menu":
        if st.sidebar.button("Go to Dashboard"):
            st.session_state.view_state = "dashboard"
            st.rerun()

        st.write("Welcome to Sakthi Chits Fund Management")
        st.write("Please select an option from the sidebar.")

    elif st.session_state.view_state == "dashboard":
        if st.sidebar.button("Menu"):
            st.session_state.view_state = "menu"
            st.rerun()

        st.header("Dashboard")
        
        DATA_FILE = "customers.json"
        customer_data = load_data()
        
        if customer_data:
            df = pd.DataFrame.from_dict(customer_data, orient='index')
            st.dataframe(df)

            customer_id = st.selectbox("Select Customer", list(customer_data.keys()))
            if customer_id and st.button("Generate Invoice"):
                customer = customer_data[customer_id]
                new_invoice_no = generate_invoice_no(customer_data)
                
                # Add basic transaction logic placeholder
                txn = {
                    "invoice_no": new_invoice_no,
                    "date": datetime.datetime.now().strftime("%Y-%m-%d"),
                    "amount": 1000  # Example amount
                }
                if "transactions" not in customer:
                    customer["transactions"] = []
                customer["transactions"].append(txn)
                save_data(customer_data)
                st.success(f"Invoice {new_invoice_no} generated!")

                html_content = f"<h1>Invoice {new_invoice_no}</h1><p>Date: {txn['date']}</p>"
                st.markdown(generate_pdf_download_link(html_content), unsafe_allow_html=True)

        if st.button("Logout"):
            st.session_state.view_state = "menu"
            st.rerun()

if __name__ == "__main__":
    main()
