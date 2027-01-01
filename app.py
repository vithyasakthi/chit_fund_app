import base64
import datetime
def generate_pdf_download_link(html):
    b64 = base64.b64encode(html.encode()).decode()
    return f'<a href="data:application/pdf;base64,{b64}" download="invoice.pdf">Download PDF</a>'

# இன்வாய்ஸ் காட்சியில் இதைப் பயன்படுத்தவும்
# st.markdown(generate_pdf_download_link(invoice_html), unsafe_allow_html=True)
import json
import os
import pandas as pd
import streamlit as st

DATA_FILE = "customers.json"


# JSON கோப்பிலிருந்து தரவை ஏற்கும் செயல்பாடு
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


# JSON கோப்பில் தரவைச் சேமிக்கும் செயல்பாடு
def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)


# அடுத்த இன்வாய்ஸ் எண்ணை உருவாக்கும் செயல்பாடு
def generate_invoice_no(customer_data):
    all_transactions = []
    for customer in customer_data.values():
        all_transactions.extend(child.get("transactions", []) for child in [customer])
    
    # We collect all invoice numbers to find the maximum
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

# முகப்புப் பக்கம்
def main():
    st.title("Sakthi Chitfunds Management")
    
    if "customers" not in st.session_state:
        st.session_state.customers = load_data()

    if "view_state" not in st.session_state:
        st.session_state.view_state = "home"
    if "selected_customer" not in st.session_state:
        st.session_state.selected_customer = None

    menu = st.sidebar.radio("Go to", ["Home", "Customers", "Totals"])

    if menu == "Home":
        st.write("Welcome to Sakthi Chitfunds")
    
    elif menu == "Customers":
        render_customer_view()

    elif menu == "Totals":
        render_totals_view()

def render_customer_view():
    customers = st.session_state.customers
    
    if st.session_state.selected_customer is None:
        st.header("Customers List")
        for customer_id, info in customers.items():
            if st.button(f"{info['name']} - {info['phone']}", key=customer_id):
                st.session_state.selected_customer = customer_id
                st.rerun()
        
        st.subheader("Add New Customer")
        with st.form("add_customer_form"):
            name = st.text_input("Name")
            phone = st.text_input("Phone Number")
            submit = st.form_submit_button("Save Customer")
            if submit and name and phone:
                c_id = phone.strip()
                customers[c_id] = {"name": name, "phone": phone, "transactions": []}
                save_data(customers)
                st.success("Customer saved!")
                st.rerun()
    else:
        customer_id = st.session_state.selected_customer
        customer = customers[customer_id]
        
        if st.button("<- Back to Customers"):
            st.session_state.selected_customer = None
            st.rerun()

        st.header(f"Transactions for {customer['name']}")
        st.write(f"Phone: {customer['phone']}")

        # கணக்கீடுகள்
        paid_amount = sum(float(txn.get("amount", 0)) for txn in customer["transactions"] if txn.get("status") == "Paid")
        unpaid_amount = sum(float(txn.get("amount", 0)) for txn in customer["transactions"] if txn.get("status") == "Unpaid")
        total_amount = paid_amount + unpaid_amount

        col1, col2, col3 = st.columns(3)
        col1.metric("Paid Amount", f"Rs. {paid_amount:,.2f}")
        col2.metric("Unpaid Amount", f"Rs. {unpaid_amount:,.2f}")
        col3.metric("Total Amount", f"Rs. {total_amount:,.2f}")

        st.subheader("Transaction History")
        
        # எடிட் செய்யக்கூடிய அட்டவணை
        df = pd.DataFrame(customer["transactions"])
        if not df.empty:
            edited_df = st.data_editor(
                df[["invoice_no", "order_no", "date", "name", "status", "qty", "rate", "amount"]],
                key="txn_editor",
                use_container_width=True
            )
            if st.button("Save Changes"):
                customer["transactions"] = edited_df.to_dict('records')
                save_data(customers)
                st.success("Changes saved!")
                st.rerun()
        else:
            st.write("No transactions yet.")

        # புதிய பரிவர்த்தனை சேர்க்க
        with st.form("add_trans_form"):
            st.subheader("Add Transaction")
            order_no = st.number_input("Order Number", min_value=1, step=1)
            date = st.date_input("Date", datetime.date.today())
            name = st.text_input("Name")
            status = st.selectbox("Status", ["Unpaid", "Paid"])
            qty = st.number_input("Quantity", min_value=1, step=1)
            rate = st.number_input("Rate", min_value=0.0, step=100.0)
            
            submit_txn = st.form_submit_button("Save Transaction")
            if submit_txn:
                amount = qty * rate
                invoice_no = generate_invoice_no(customers) # தானாகவே இன்வாய்ஸ் எண் உருவாக்கப்படும்
                
                new_txn = {
                    "invoice_no": invoice_no,
                    "order_no": order_no,
                    "date": str(date),
                    "name": name,
                    "status": status,
                    "qty": qty,
                    "rate": rate,
                    "amount": amount
                }
                customer["transactions"].append(new_txn)
                save_data(customers)
                st.success(f"Transaction saved with Invoice No: {invoice_no}")
                st.rerun()

        # இன்வாய்ஸ் பில் பிரிண்ட் செய்யும் பகுதி
        st.subheader("Generate & View Invoice")
        invoice_options = [txn["invoice_no"] for txn in customer["transactions"] if "invoice_no" in txn]
        if invoice_options:
            selected_inv = st.selectbox("Select Invoice Number to View", invoice_options)
            view_invoice(customer, selected_inv)

def render_totals_view():
    st.header("Totals View")
    customers = st.session_state.customers
    total_revenue = 0
    for customer in customers.values():
        for txn in customer["transactions"]:
            total_revenue += float(txn.get("amount", 0))
    st.metric("Total Revenue", f"Rs. {total_revenue:,.2f}")

# இன்வாய்ஸ் பில்லைக் காட்டும் செயல்பாடு
def view_invoice(customer, invoice_no):
    txn = next((item for item in customer["transactions"] if item["invoice_no"] == invoice_no), None)
    if not txn:
        return

    st.write("---")
    st.title("TAX INVOICE")
    
    col1, col2 = st.columns(2)
    with col1:
        st.write("### Sakthi Sitpance")
        st.write("Tamil Nadu, India")
        st.write("Ph: 7418362441")
    with col2:
        st.write(f"**Invoice No:** {txn.get('invoice_no')}")
        st.write(f"**Date:** {txn.get('date')}")
        st.write(f"**Terms:** Due on Receipt")

    st.write("---")
    st.write(f"**Bill To:** {customer['name']}")
    st.write(f"**Phone:** {customer['phone']}")
    st.write("---")

    # பொருட்களின் விவரங்கள் (Items)
    items_data = [{
        "Description": txn.get("name", "Item"),
        "Quantity": txn.get("qty"),
        "Rate": txn.get("rate"),
        "Amount": txn.get("amount")
    }]
    st.table(pd.DataFrame(items_data))

    col3, col4 = st.columns([2, 1])
    with col3:
        st.write(f"**Status:** {txn.get('status')}")
    with col4:
        st.write(f"**Sub Total:** Rs. {txn.get('amount'):,.2f}")
        st.write(f"**Total:** Rs. {txn.get('amount'):,.2f}")

    if txn.get("status") == "Unpaid":
        st.error(f"**Balance Due:** Rs. {txn.get('amount'):,.2f}")
    else:
        st.success("Amount Paid")

    st.write("---")
    st.write("Thank you for your business.")
    st.write("Authorized Signature")

if __name__ == '__main__':
    main()

