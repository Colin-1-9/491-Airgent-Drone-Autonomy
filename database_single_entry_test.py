import sqlite3
import glob

if not glob.glob("test.db"):
    print("Database test.db not found in current working directory, creating")

connect = sqlite3.connect("test.db")
cursor = connect.cursor() 
    

if (cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone() ) == None:
    print("User Drone List Table not found: creating")
    cursor.execute("CREATE TABLE drone_list(drone_type, drone_nickname)")
    print("User Drone List Table created")

entry = input("Input tuple (drone_type, drone_nickname) to test.db: \n")

cursor.execute(f"INSERT INTO drone_list VALUES {entry}")
connect.commit()

res = cursor.execute("SELECT drone_nickname FROM drone_list")
print(f"Current List of Drones: {res.fetchall()}")