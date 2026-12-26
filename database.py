import oracledb

oracledb.init_oracle_client(
    lib_dir=r"C:\Users\DELL\Downloads\instantclient-basic-windows.x64-23.26.4.0.0\instantclient_23_26"
)

def get_connection():
    try:
        conn = oracledb.connect(
            user="mini",
            password="minidbms123",
            dsn="localhost:1521/XE"
        )

        print("Oracle Connected Successfully!")
        return conn

    except Exception as e:
        print("Connection Error:", e)
        return None


if __name__ == "__main__":
    get_connection()