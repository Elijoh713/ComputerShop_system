import streamlit as st

from streamlit_db import get_db

db = get_db()
transactions = db.list_transactions()
st.title("Transactions")

transaction_types = sorted({row["transaction_type"] for row in transactions})
filter_options = ["All"] + transaction_types
selected_type = st.selectbox("Transaction type", filter_options)
if selected_type != "All":
    transactions = [
        row for row in transactions if row["transaction_type"] == selected_type
    ]

st.dataframe(
    [
        {
            "Transaction": row["id"],
            "Date": row["created_at"].replace("T", " "),
            "Type": row["transaction_type"],
            "Description": row["description"],
            "Customer": row["customer_name"] or "Walk-in",
            "Total (PHP)": row["amount"],
            "Paid (PHP)": row["amount_paid"],
            "Change (PHP)": row["change_due"],
        }
        for row in transactions
    ],
    hide_index=True,
    alt="Recent ComShop transactions",
)


if transactions:
    st.subheader("Receipt")
    selected_id = st.selectbox(
        "Choose a transaction",
        [row["id"] for row in transactions],
        format_func=lambda transaction_id: next(
            f"#{row['id']} - {row['created_at'].replace('T', ' ')} - {row['description']}"
            for row in transactions if row["id"] == transaction_id
        ),
    )
    receipt = db.get_transaction(selected_id)
    items = db.connection.execute(
        """SELECT item_type, quantity, unit_price, line_total
           FROM transaction_items WHERE transaction_id=? ORDER BY id""",
        (selected_id,),
    ).fetchall()
    with st.container(border=True):
        st.subheader(f"ComShop receipt #{receipt['id']}")
        st.write(f"Date: {receipt['created_at'].replace('T', ' ')}")
        st.write(f"Customer: {receipt['customer_name'] or 'Walk-in'}")
        st.write(f"Description: {receipt['description']}")
        if items:
            st.dataframe(
                [{"Item": item["item_type"], "Quantity": item["quantity"],
                  "Unit price (PHP)": item["unit_price"],
                  "Line total (PHP)": item["line_total"]} for item in items],
                hide_index=True, alt="Receipt line items",
            )
        st.write(f"Total: PHP {receipt['amount']:.2f}")
        st.write(f"Paid: PHP {receipt['amount_paid']:.2f}")
        st.write(f"Change: PHP {receipt['change_due']:.2f}")
