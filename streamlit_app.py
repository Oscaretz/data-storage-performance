# streamlit_app.py
import streamlit as st
import pandas as pd
import sqlite3
import time
import psutil
from pymongo import MongoClient

# -------- FUNCIONES --------
def get_memory_usage():
    process = psutil.Process()
    return process.memory_info().rss / (1024 * 1024)  # MB

def generate_data(n_rows):
    data = {
        "order_id": range(1, n_rows + 1),
        "product": ["Item" + str(i % 100) for i in range(1, n_rows + 1)],
        "price": [i % 50 + 10 for i in range(1, n_rows + 1)],
        "quantity": [i % 5 + 1 for i in range(1, n_rows + 1)]
    }
    return pd.DataFrame(data)

# -------- STREAMLIT UI --------
st.title("Relational vs Non-Relational DB Benchmark")
st.markdown("""
This app demonstrates why CSV fits relational DBs and JSON fits NoSQL.
Performance metrics (time & memory) are measured for queries.
""")

n_rows = st.slider("Number of rows in dataset", 1000, 50000, 10000, step=1000)
df = generate_data(n_rows)
st.write("Sample Data", df.head())

# -------- SQL / SQLite --------
st.subheader("Relational DB (CSV → SQLite)")

conn = sqlite3.connect(":memory:")  # In-memory DB for demo
df.to_sql("orders", conn, if_exists="replace", index=False)
cursor = conn.cursor()

start = time.time()
mem_before = get_memory_usage()

cursor.execute("""
SELECT product, SUM(price * quantity) as revenue
FROM orders
GROUP BY product
ORDER BY revenue DESC
LIMIT 5
""")
sql_result = cursor.fetchall()

mem_after = get_memory_usage()
end = time.time()

st.write("Top products (SQL):", sql_result)
st.write(f"Time: {end - start:.4f} s | Memory: {mem_after - mem_before:.2f} MB")
conn.close()

# -------- NoSQL / MongoDB Atlas --------
st.subheader("Non-Relational DB (JSON → MongoDB Atlas)")


mongo_uri = st.secrets["mongo"]["uri"]
client = MongoClient(mongo_uri)
db = client["ecommerce_demo"]
col = db["orders"]
col.drop()
col.insert_many(df.to_dict(orient="records"))

start = time.time()
mem_before = get_memory_usage()

pipeline = [
    {"$group": {"_id": "$product", "revenue": {"$sum": {"$multiply": ["$price", "$quantity"]}}}},
    {"$sort": {"revenue": -1}},
    {"$limit": 5}
]
mongo_result = list(col.aggregate(pipeline))

mem_after = get_memory_usage()
end = time.time()

st.write("Top products (MongoDB):", mongo_result)
st.write(f"Time: {end - start:.4f} s | Memory: {mem_after - mem_before:.2f} MB")
