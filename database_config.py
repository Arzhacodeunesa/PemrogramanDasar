from flask_mysqldb import MySQL
import MySQLdb

conn = MySQLdb.connect(
    host="localhost",
    user="root",
    passwd="",
    db="hospital_system"
)
cursor = conn.cursor()
cursor.execute("SHOW TABLES;")
print(cursor.fetchall())
