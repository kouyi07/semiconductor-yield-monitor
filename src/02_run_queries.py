import sqlite3, glob
import pandas as pd

conn = sqlite3.connect("data/secom.db")
for path in sorted (glob.glob("sql/*.sql")):
    print(f"\n=== {path} ===")
    print(pd.read_sql(open(path).read(), conn).head(14))
conn.close()