import oracledb

oracledb.init_oracle_client(
    lib_dir=r"C:\Users\DELL\Downloads\instantclient-basic-windows.x64-23.26.4.0.0\instantclient_23_26"
)

from database import get_connection

conn = get_connection()

if conn:
    print("Oracle Database Connected Successfully!")

    cursor = conn.cursor()

    cursor.execute("SELECT table_name FROM user_tables")

    for table in cursor:
        print(table[0])

    cursor.close()
    conn.close()

else:
    print("Connection Failed!")