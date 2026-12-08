import requests
import sqlite3

API_URL = "https://openlibrary.org/search.json?q=python&limit=10"

def fetch_books():
    docs =requests.get(API_URL, timeout=10).json()["docs"]
    return [(d.get("title"), (d.get("author_name") or ["unknown"])[0], d.get("first_publish_year")) for d in docs]

def store_books(books):
    conn = sqlite3.connect("books.db")
    conn.execute("create table if not exists books (title text, author text, year integer)")
    conn.executemany("insert into books values (?, ?, ?)", books)
    conn.commit()
    conn.close()

def show_books():
    conn = sqlite3.connect("books.db")
    for row in conn.execute("select title, author, year from books"):
        print(row)
    conn.close()

if __name__ == "__main__":
    store_books(fetch_books())
    show_books()
