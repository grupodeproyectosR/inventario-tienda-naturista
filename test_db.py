import pymysql

try:
    con = pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="tienda_naturista"
    )

    print("Conexion OK")

    con.close()

except Exception as e:
    print(e)
