from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import sqlite3, os

DB = os.getenv("DATABASE_PATH", "divar_radar.db")
app = FastAPI(title="Divar Radar")

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, brand TEXT DEFAULT '',
            min_price INTEGER, max_price INTEGER,
            min_year INTEGER, max_year INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id TEXT UNIQUE, title TEXT NOT NULL,
            price INTEGER, year INTEGER, mileage INTEGER,
            city TEXT DEFAULT 'مشهد', url TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        count = c.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
        if count == 0:
            samples = [
                ("demo-1","پژو ۲۰۶ تیپ ۲ مدل ۱۳۹۸",520000000,1398,120000,"مشهد",""),
                ("demo-2","سمند LX مدل ۱۳۹۶",410000000,1396,165000,"مشهد",""),
                ("demo-3","پراید ۱۳۱ مدل ۱۳۹۰",210000000,1390,220000,"مشهد",""),
            ]
            c.executemany("INSERT INTO listings(source_id,title,price,year,mileage,city,url) VALUES(?,?,?,?,?,?,?)", samples)

init_db()

class SearchIn(BaseModel):
    title: str
    brand: str = ""
    min_price: Optional[int] = None
    max_price: Optional[int] = None
    min_year: Optional[int] = None
    max_year: Optional[int] = None

@app.get("/api/listings")
def listings(q: str = "", min_price: Optional[int] = None,
             max_price: Optional[int] = None,
             min_year: Optional[int] = None, max_year: Optional[int] = None):
    sql = "SELECT * FROM listings WHERE city='مشهد'"
    args = []
    if q:
        sql += " AND title LIKE ?"; args.append(f"%{q}%")
    if min_price is not None:
        sql += " AND price >= ?"; args.append(min_price)
    if max_price is not None:
        sql += " AND price <= ?"; args.append(max_price)
    if min_year is not None:
        sql += " AND year >= ?"; args.append(min_year)
    if max_year is not None:
        sql += " AND year <= ?"; args.append(max_year)
    sql += " ORDER BY id DESC"
    with db() as c:
        rows = c.execute(sql, args).fetchall()
    return [dict(r) for r in rows]

@app.get("/api/searches")
def get_searches():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM searches ORDER BY id DESC")]

@app.post("/api/searches")
def save_search(item: SearchIn):
    with db() as c:
        cur = c.execute("""INSERT INTO searches(title,brand,min_price,max_price,min_year,max_year)
            VALUES(?,?,?,?,?,?)""",
            (item.title,item.brand,item.min_price,item.max_price,item.min_year,item.max_year))
        return {"id": cur.lastrowid, "message": "جست‌وجو ذخیره شد"}

@app.delete("/api/searches/{search_id}")
def delete_search(search_id: int):
    with db() as c:
        c.execute("DELETE FROM searches WHERE id=?", (search_id,))
    return {"ok": True}

@app.get("/")
def home():
    return FileResponse("static/index.html")

app.mount("/static", StaticFiles(directory="static"), name="static")
