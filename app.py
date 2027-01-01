import base64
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
                    pass
    return f"INV-{max_num + 1:03d}"


def render_totals_view():
    st.header("Totals View")
    customers = st.session_state.customers
    total_revenue = 0.0
    paid_amount = 0.0
    unpaid_amount = 0.0

    for customer in customers.values():
        for txn in customer.get("transactions", []):
            amt = float(txn.get("amount", 0))
            status = txn.get("status", "Unpaid")
            total_revenue += amt
            if status == "Paid":
                paid_amount += amt
            else:
                unpaid_amount += amt

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Revenue", f"Rs. {total_revenue:,.2f}")
    col2.metric("Paid Amount", f"Rs. {paid_amount:,.2f}")
    col3.metric("Unpaid Amount", f"Rs. {unpaid_amount:,.2f}")


def render_customer_view():
    customers = st.session_state.customers

    if st.session_state.selected_customer is None:
        st.subheader("Customers List")
        if not customers:
            st.write("No customers yet.")
        for cid, customer in customers.items():
            if st.button(f"{customer['name']} - {customer['phone']}", key=cid):
                st.session_state.selected_customer = cid
                st.rerun()

        st.subheader("Add New Customer")
        with st.form("add_cust_form"):
            name = st.text_input("Name")
            phone = st.text_input("Phone Number")
            submitted = st.form_submit_button("Save Customer")
            if submitted and name and phone:
                cust_id = phone
                customers[cust_id] = {"name": name, "phone": phone, "transactions": []}
                save_data(customers)
                st.rerun()
    else:
        cid = st.session_state.selected_customer
        customer = customers.get(cid)

        if not customer:
            st.session_state.selected_customer = None
            st.rerun()

        if st.button("← Back to Customers"):
            st.session_state.selected_customer = None
            st.rerun()

        st.header(f"Transactions for {customer['name']}")
        st.write(f"Phone: {customer['phone']}")

        paid_amount = sum(
            float(txn.get("amount", 0))
            for txn in customer["transactions"]
            if txn.get("status") == "Paid"
        )
        unpaid_amount = sum(
            float(txn.get("amount", 0))
            for txn in customer["transactions"]
            if txn.get("status") == "Unpaid"
        )
        total_amount = paid_amount + unpaid_amount

        col1, col2, col3 = st.columns(3)
        col1.metric("Paid Amount", f"Rs. {paid_amount:,.2f}")
        col2.metric("Unpaid Amount", f"Rs. {unpaid_amount:,.2f}")
        col3.metric("Total Amount", f"Rs. {total_amount:,.2f}")

        st.subheader("Transaction History")
        transactions = customer["transactions"]
        if transactions:
            df = pd.DataFrame(transactions)
            edited_df = st.data_editor(df, use_container_width=True)
            if st.button("Save Changes"):
                customer["transactions"] = edited_df.to_dict("records")
                save_data(customers)
                st.success("Changes saved!")
                st.rerun()
        else:
            st.write("No transactions yet.")

        st.subheader("Add Transaction")
        with st.form("add_trans_form"):
            order_no = st.number_input("Order Number", min_value=1, step=1)
            date = st.date_input("Date", datetime.date.today())
            name = st.text_input("Name")
            status = st.selectbox("Status", ["Unpaid", "Paid"])
            qty = st.number_input("Quantity", min_value=0, step=1, value=1)
            rate = st.number_input("Rate", min_value=0.0, step=100.0, value=0.0)
            submitted = st.form_submit_button("Save Transaction")

            if submitted:
                amount = qty * rate
                invoice_no = generate_invoice_no(customers)
                new_txn = {
                    "invoice_no": invoice_no,
                    "order_no": order_no,
                    "date": str(date),
                    "name": name,
                    "status": status,
                    "qty": qty,
                    "rate": rate,
                    "amount": amount,
                }
                customer["transactions"].append(new_txn)
                save_data(customers)
                st.rerun()

        st.subheader("Generate & View Invoice")
        invoice_options = [
            txn["invoice_no"] for txn in transactions if "invoice_no" in txn
        ]
        selected_inv = st.selectbox("Select Invoice Number to View", invoice_options)

        if selected_inv:
            txn = next(
                (t for t in transactions if t.get("invoice_no") == selected_inv), None
            )
            if txn:
                st.write("---")
                colA, colB = st.columns(2)
                with colA:
                    st.write("### Sakthi Sitpance")
                    st.write("Tamil Nadu, India")
                    st.write("Ph: 7418362441")
                with colB:
                    st.write(f"Invoice No: {txn.get('invoice_no')}")
                    st.write(f"Date: {txn.get('date')}")
                    st.write("Terms: Due on Receipt")

                st.write("---")
                st.write(f"Bill To: {customer['name']}")
                st.write(f"Phone: {customer['phone']}")
                st.write("---")

                items_data = [
                    {
                        "Description": txn.get("name", "Item"),
                        "Quantity": txn.get("qty"),
                        "Rate": txn.get("rate"),
                        "Amount": txn.get("amount"),
                    }
                ]
                st.table(pd.DataFrame(items_data))

                colC, colD = st.columns([2, 1])
                with colC:
                    st.write(f"Status: {txn.get('status')}")
                with colD:
                    st.write(f"Sub Total: Rs. {txn.get('amount', 0):,.2f}")
                    st.write(f"Total: Rs. {txn.get('amount', 0):,.2f}")

                if txn.get("status") == "Unpaid":
                    st.error(f"Balance Due: Rs. {txn.get('amount', 0):,.2f}")
                else:
                    st.success("Amount Paid")

                st.write("---")
                st.write("Thank you for your business.")
                st.write("Authorized Signature")

                invoice_html = f"""
<h1>Sakthi Sitpance</h1>
<p>Invoice No: {txn.get('invoice_no')}</p>
<p>Date: {txn.get('date')}</p>
<p>Bill To: {customer['name']}</p>
<p>Amount: {txn.get('amount')}</p>
"""
                st.markdown(
                    generate_pdf_download_link(invoice_html), unsafe_allow_html=True
                )
                st.write("---")


def main():
    st.title("Sakthi Chitfunds Management")

    if "customers" not in st.session_state:
        st.session_state.customers = load_data()

    if "view_state" not in st.session_state:
        st.session_state.view_state = "Home"

    if "selected_customer" not in st.session_state:
        st.session_state.selected_customer = None

    menu = st.sidebar.radio("Go to:", ["Home", "Customers", "Totals"])

    if menu == "Home":
        st.write("Welcome to Sakthi Chitfunds")
    elif menu == "Customers":
        render_customer_view()
    elif menu == "Totals":
        render_totals_view()


if __name__ == "__main__":
    main()
