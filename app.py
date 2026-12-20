import streamlit as st
import pandas as pd
import sqlite3
import altair as alt
from datetime import date

# --------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="💰",
    layout="wide"
)

# --------------------------------
# 2. DATABASE CONNECTION
# --------------------------------

conn = sqlite3.connect(
    "expenses.db",
    check_same_thread=False
)

cursor = conn.cursor()

# Expenses table
cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expense_date TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    description TEXT
)
""")

# Monthly budget table
cursor.execute("""
CREATE TABLE IF NOT EXISTS budgets (
    month TEXT PRIMARY KEY,
    amount REAL NOT NULL
)
""")

conn.commit()

# --------------------------------
# 3. GET CURRENT MONTH
# --------------------------------

current_month = date.today().strftime("%Y-%m")

# --------------------------------
# 4. APPLICATION HEADER
# --------------------------------

st.title("💰 Personal Expense Tracker")

st.write(
    "Track your expenses, manage your budget "
    "and take control of your money."
)

st.divider()

# --------------------------------
# 5. SIDEBAR NAVIGATION
# --------------------------------

st.sidebar.title("Navigation")

menu = st.sidebar.radio(
    "Select a page",
    [
        "Dashboard",
        "Set Budget",
        "Add Expense",
        "Expense History",
        "Delete Expense"
    ]
)

# --------------------------------
# 6. FETCH EXPENSE DATA
# --------------------------------

df = pd.read_sql_query(
    """
    SELECT * FROM expenses
    ORDER BY expense_date DESC
    """,
    conn
)

if not df.empty:
    df["expense_date"] = pd.to_datetime(
        df["expense_date"]
    )

# --------------------------------
# 7. FETCH MONTHLY BUDGET
# --------------------------------

cursor.execute(
    "SELECT amount FROM budgets WHERE month = ?",
    (current_month,)
)

budget_result = cursor.fetchone()

monthly_budget = (
    budget_result[0] if budget_result else 0
)

# Calculate current month's expenses
if not df.empty:

    monthly_expenses = df[
        df["expense_date"].dt.strftime("%Y-%m")
        == current_month
    ]

    total_spent = monthly_expenses["amount"].sum()

else:

    monthly_expenses = pd.DataFrame()
    total_spent = 0

remaining_budget = monthly_budget - total_spent

# --------------------------------
# 8. DASHBOARD
# --------------------------------

if menu == "Dashboard":

    st.header("📊 Monthly Dashboard")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Monthly Budget",
        f"₹{monthly_budget:,.2f}"
    )

    col2.metric(
        "Total Paid / Spent",
        f"₹{total_spent:,.2f}"
    )

    col3.metric(
        "Remaining Balance",
        f"₹{remaining_budget:,.2f}"
    )

    st.divider()

    st.subheader("💳 Budget Overview")

    if monthly_budget > 0:

        progress = total_spent / monthly_budget

        st.progress(
            min(progress, 1.0)
        )

        st.write(
            f"You have used {progress * 100:.1f}% "
            "of your monthly budget."
        )

        if remaining_budget > 0:

            st.success(
                f"₹{remaining_budget:,.2f} remaining "
                "in your budget. Keep saving!"
            )

        elif remaining_budget == 0:

            st.warning(
                "You've used your entire monthly budget!"
            )

        else:

            st.error(
                f"You have exceeded your budget by "
                f"₹{abs(remaining_budget):,.2f}!"
            )

    else:

        st.info(
            "You haven't set a monthly budget yet. "
            "Go to Set Budget to get started."
        )

    st.divider()

    # Category spending chart

    st.subheader("📈 Spending by Category")

    if not monthly_expenses.empty:

        category_data = (
            monthly_expenses.groupby("category", as_index=False)["amount"]
            .sum()
        )

        chart = (
            alt.Chart(category_data)
            .mark_bar(size=30)
            .encode(
                x=alt.X(
                    "category:N",
                    title="Category",
                    sort="-y"
                ),
                y=alt.Y(
                    "amount:Q",
                    title="Amount (₹)"
                ),
                tooltip=[
                    alt.Tooltip("category:N", title="Category"),
                    alt.Tooltip("amount:Q", title="Amount", format=",.2f")
                ]
            )
            .properties(height=300)
        )

        st.altair_chart(
            chart,
            use_container_width=True
        )

    else:

        st.info("No expenses recorded this month.")

    # Recent transactions

    st.subheader("🧾 Recent Transactions")

    if not monthly_expenses.empty:

        st.dataframe(
            monthly_expenses.head(5),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("Your recent transactions will appear here.")

# --------------------------------
# 9. SET BUDGET
# --------------------------------

elif menu == "Set Budget":

    st.header("🎯 Set Your Monthly Budget")

    st.write(
        "Decide how much money you want to spend "
        "this month."
    )

    st.write(
        f"Current month: {date.today().strftime('%B %Y')}"
    )

    with st.form("budget_form"):

        new_budget = st.number_input(
            "Enter Monthly Budget (₹)",
            min_value=0.0,
            value=float(monthly_budget),
            step=500.0
        )

        submitted = st.form_submit_button(
            "Save Monthly Budget"
        )

        if submitted:

            if new_budget <= 0:

                st.error("Please enter a budget greater than zero.")

            else:

                cursor.execute(
                    """
                    INSERT INTO budgets (month, amount)
                    VALUES (?, ?)
                    ON CONFLICT(month)
                    DO UPDATE SET amount = excluded.amount
                    """,
                    (current_month, new_budget)
                )

                conn.commit()

                st.success("Monthly budget saved successfully!")

                st.rerun()

# --------------------------------
# 10. ADD EXPENSE
# --------------------------------

elif menu == "Add Expense":

    st.header("➕ Add New Expense")

    st.caption(
        "Tip: Press Enter while entering your expense "
        "to submit the form."
    )

    with st.form("expense_form"):

        expense_date = st.date_input(
            "Expense Date",
            value=date.today()
        )

        category = st.selectbox(
            "Select Category",
            [
                "Food",
                "Travel",
                "Shopping",
                "Education",
                "Bills",
                "Entertainment",
                "Health",
                "Other"
            ]
        )

        amount = st.number_input(
            "Amount (₹)",
            min_value=1.0,
            step=10.0
        )

        description = st.text_input(
            "Description",
            placeholder="Example: Lunch, Bus fare..."
        )

        submitted = st.form_submit_button(
            "Save Expense"
        )

        if submitted:

            cursor.execute(
                """
                INSERT INTO expenses
                (expense_date, category, amount, description)
                VALUES (?, ?, ?, ?)
                """,
                (
                    str(expense_date),
                    category,
                    amount,
                    description
                )
            )

            conn.commit()

            st.success("Expense added successfully!")

            st.rerun()

# --------------------------------
# 11. EXPENSE HISTORY
# --------------------------------

elif menu == "Expense History":

    st.header("📜 Expense History")

    if not df.empty:

        categories = [
            "All"
        ] + sorted(df["category"].unique().tolist())

        selected_category = st.selectbox(
            "Filter by Category",
            categories
        )

        filtered_df = df.copy()

        if selected_category != "All":

            filtered_df = filtered_df[
                filtered_df["category"] == selected_category
            ]

        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )

        csv = filtered_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "⬇️ Download Expenses",
            data=csv,
            file_name="my_expenses.csv",
            mime="text/csv"
        )

    else:

        st.info("No expenses recorded yet.")

# --------------------------------
# 12. DELETE EXPENSE
# --------------------------------

elif menu == "Delete Expense":

    st.header("🗑️ Delete an Expense")

    if not df.empty:

        selected_id = st.selectbox(
            "Select Expense ID",
            df["id"].tolist()
        )

        selected_expense = df[
            df["id"] == selected_id
        ].iloc[0]

        st.write(
            f"Category: {selected_expense['category']}"
        )

        st.write(
            f"Amount: ₹{selected_expense['amount']}"
        )

        st.write(
            f"Description: {selected_expense['description']}"
        )

        if st.button("Delete Expense", type="primary"):

            cursor.execute(
                "DELETE FROM expenses WHERE id = ?",
                (selected_id,)
            )

            conn.commit()

            st.success("Expense deleted successfully!")

            st.rerun()

    else:

        st.info("No expenses available to delete.")

# --------------------------------
# 13. CLOSE DATABASE
# --------------------------------

conn.close()
