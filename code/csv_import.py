import csv
import sqlite3

def read_users(path):
    with open(path, newline="") as f:
        return [(row["name"], row["email"]) for row in csv.DictReader(f)]

def store_users(users):
    conn = sqlite3.connect("users.db")
    conn.execute("create table if not exists users (name text, email text)")
    conn.executemany("insert into users values (?, ?)", users)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    store_users(read_users("users.csv"))
    print("imported")
