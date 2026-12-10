import os
import io
import sqlite3
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.title("Student Performance Analytics and Management System")

base_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(base_dir, "student_performance.db")

df = pd.read_csv('/Users/diya/Desktop/diya/mca/2nd/python/labpy/spf.csv')

missing_before = df.isnull().sum()
for col in df.columns:
    if df[col].isnull().sum() > 0:
        if df[col].dtype == "object" or str(df[col].dtype) == "str":
            df[col] = df[col].fillna(df[col].mode()[0])
        else:
            df[col] = df[col].fillna(df[col].median())

df["Study_Efficiency"] = np.round(df["Exam_Score"] / df["Hours_Studied"], 2)

def get_category(score):
    if score >= 80:
        return "Excellent"
    elif score >= 60:
        return "Good"
    else:
        return "Needs Improvement"

df["Performance_Category"] = df["Exam_Score"].apply(get_category)

tab1, tab2, tab3 = st.tabs(["Data & NumPy Analysis", "Interactive Dashboard", "SQLite Management"])

with tab1:
    st.subheader("First 10 Records")
    st.dataframe(df.head(10))

    st.subheader("Dataset Info")
    st.write(df.shape)
    st.write(df.describe())

    st.subheader("Missing Values (Before vs After)")
    c1, c2 = st.columns(2)
    c1.write("Before handling:")
    c1.write(missing_before[missing_before > 0])
    c2.write("After handling:")
    c2.write(df.isnull().sum())

    #numpy
    st.subheader("NumPy Statistics")
    hours = df["Hours_Studied"].to_numpy()
    st.write("Mean Exam Score:", round(float(np.mean(df["Exam_Score"])), 2))
    st.write("Median Exam Score:", float(np.median(df["Exam_Score"])))
    st.write("Std Dev of Exam Score:", round(float(np.std(df["Exam_Score"])), 2))
    st.write("Min Hours Studied:", int(np.min(hours)))
    st.write("Max Hours Studied:", int(np.max(hours)))
    st.write("Students scoring above 80:", int(np.sum(df["Exam_Score"] > 80)))

    st.subheader("New Columns Preview")
    st.dataframe(df[["Hours_Studied", "Exam_Score", "Study_Efficiency", "Performance_Category"]].head(10))

with tab2:
    st.subheader("Filters")
    f1, f2, f3, f4 = st.columns(4)
    g_sel = f1.multiselect("Gender", df["Gender"].unique(), default=df["Gender"].unique())
    p_sel = f2.multiselect("Parental Involvement", df["Parental_Involvement"].unique(), default=df["Parental_Involvement"].unique())
    r_sel = f3.multiselect("Access to Resources", df["Access_to_Resources"].unique(), default=df["Access_to_Resources"].unique())
    m_sel = f4.multiselect("Motivation Level", df["Motivation_Level"].unique(), default=df["Motivation_Level"].unique())

    fdf = df[
        df["Gender"].isin(g_sel)
        & df["Parental_Involvement"].isin(p_sel)
        & df["Access_to_Resources"].isin(r_sel)
        & df["Motivation_Level"].isin(m_sel)
    ]

    if fdf.empty:
        st.warning("No records match the selected filters.")
    else:
        st.subheader("Overall Student Statistics")
        m1, m2, m3 = st.columns(3)
        m1.metric("Avg Exam Score", round(fdf["Exam_Score"].mean(), 2))
        m2.metric("Avg Attendance", round(fdf["Attendance"].mean(), 2))
        m3.metric("Avg Study Hours", round(fdf["Hours_Studied"].mean(), 2))

        #visu
        st.subheader("Visualizations")
        col1, col2 = st.columns(2)

        with col1:
            fig, ax = plt.subplots()
            avg_g = fdf.groupby("Gender")["Exam_Score"].mean()
            ax.bar(avg_g.index, avg_g.values, color=["skyblue", "salmon"])
            ax.set_title("Avg Exam Score by Gender")
            ax.set_xlabel("Gender")
            ax.set_ylabel("Avg Exam Score")
            st.pyplot(fig)
            plt.close(fig)

            fig, ax = plt.subplots()
            ax.hist(fdf["Exam_Score"], bins=15, color="lightgreen", edgecolor="black")
            ax.set_title("Exam Score Distribution")
            ax.set_xlabel("Exam Score")
            ax.set_ylabel("Number of Students")
            st.pyplot(fig)
            plt.close(fig)

        with col2:
            fig, ax = plt.subplots()
            cats = fdf["Performance_Category"].value_counts()
            ax.pie(cats.values, labels=cats.index, autopct="%1.1f%%")
            ax.set_title("Performance Category Distribution")
            st.pyplot(fig)
            plt.close(fig)

            fig, ax = plt.subplots()
            ax.scatter(fdf["Hours_Studied"], fdf["Exam_Score"], alpha=0.5)
            ax.set_title("Hours Studied vs Exam Score")
            ax.set_xlabel("Hours Studied")
            ax.set_ylabel("Exam Score")
            st.pyplot(fig)
            plt.close(fig)

        # summary
        st.subheader("Avg Exam Score by Parental Involvement")
        comp = fdf.groupby("Parental_Involvement")["Exam_Score"].mean().round(2).reset_index()
        st.dataframe(comp)

        # download
        st.download_button("Download Filtered CSV", fdf.to_csv(index=False), "filtered_students.csv", "text/csv")


with tab3:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS student (
            student_id INTEGER PRIMARY KEY,
            Gender TEXT,
            Age INTEGER,
            Hours_Studied INTEGER,
            Attendance INTEGER,
            Parental_Involvement TEXT,
            Access_to_Resources TEXT,
            Motivation_Level TEXT,
            Exam_Score INTEGER
        )
    """)
    conn.commit()

    def load_csv_to_db():
        cur.execute("DELETE FROM student")
        rows = []
        # unique id 
        for i, r in df.iterrows():
            rows.append((
                i + 1, r["Gender"], None, int(r["Hours_Studied"]), int(r["Attendance"]),
                r["Parental_Involvement"], r["Access_to_Resources"], r["Motivation_Level"], int(r["Exam_Score"])
            ))
        cur.executemany("INSERT INTO student VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        conn.commit()

    #adding data from csv
    cur.execute("SELECT COUNT(*) FROM student")
    if cur.fetchone()[0] == 0:
        load_csv_to_db()

    if st.button("Reload CSV Records into Database"):
        load_csv_to_db()
        st.success("CSV records loaded into SQLite database.")

    # search
    st.subheader("Search Student by ID")
    search_id = st.number_input("Enter Student ID to Search", min_value=1, step=1)
    if st.button("Search"):
        cur.execute("SELECT * FROM student WHERE student_id = ?", (int(search_id),))
        res = cur.fetchone()
        if res:
            cols = ["student_id", "Gender", "Age", "Hours_Studied", "Attendance", "Parental_Involvement", "Access_to_Resources", "Motivation_Level", "Exam_Score"]
            st.dataframe(pd.DataFrame([res], columns=cols))
        else:
            st.warning("Student ID not found.")

    # create
    st.subheader("Add New Student")
    with st.form("add_form"):
        c1, c2, c3 = st.columns(3)
        n_gender = c1.selectbox("Gender", ["Male", "Female"])
        n_age = c2.number_input("Age", min_value=10, max_value=40, value=18)
        n_hours = c3.number_input("Hours Studied", min_value=0, max_value=100, value=20)
        n_att = c1.number_input("Attendance", min_value=0, max_value=100, value=80)
        n_score = c2.number_input("Exam Score", min_value=0, max_value=100, value=70)
        n_par = c3.selectbox("Parental Involvement", ["Low", "Medium", "High"])
        n_res = c1.selectbox("Access to Resources", ["Low", "Medium", "High"])
        n_mot = c2.selectbox("Motivation Level", ["Low", "Medium", "High"])
        if st.form_submit_button("Add Student"):
            cur.execute("SELECT IFNULL(MAX(student_id), 0) + 1 FROM student")
            new_id = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO student VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (new_id, n_gender, int(n_age), int(n_hours), int(n_att), n_par, n_res, n_mot, int(n_score))
            )
            conn.commit()
            st.success(f"Student added with ID {new_id}")

    # update nd delete
    u_col, d_col = st.columns(2)
    with u_col:
        st.subheader("Update Student")
        with st.form("upd_form"):
            u_id = st.number_input("Student ID to Update", min_value=1, step=1)
            u_gender = st.selectbox("New Gender", ["Male", "Female"])
            u_age = st.number_input("New Age", min_value=10, max_value=40, value=18)
            u_hours = st.number_input("New Hours Studied", min_value=0, max_value=100, value=20)
            u_att = st.number_input("New Attendance", min_value=0, max_value=100, value=80)
            u_score = st.number_input("New Exam Score", min_value=0, max_value=100, value=75)
            if st.form_submit_button("Update"):
                cur.execute(
                    "UPDATE student SET Gender=?, Age=?, Hours_Studied=?, Attendance=?, Exam_Score=? WHERE student_id=?",
                    (u_gender, int(u_age), int(u_hours), int(u_att), int(u_score), int(u_id))
                )
                conn.commit()
                if cur.rowcount > 0:
                    st.success("Student updated.")
                else:
                    st.warning("Student ID not found.")

    with d_col:
        st.subheader("Delete Student")
        d_id = st.number_input("Student ID to Delete", min_value=1, step=1)
        if st.button("Delete Student"):
            cur.execute("DELETE FROM student WHERE student_id = ?", (int(d_id),))
            conn.commit()
            if cur.rowcount > 0:
                st.success("Student deleted.")
            else:
                st.warning("Student ID not found.")

    # read 
    st.subheader("Student Records in Database")
    db_df = pd.read_sql_query("SELECT * FROM student", conn)
    st.dataframe(db_df)
    conn.close()
