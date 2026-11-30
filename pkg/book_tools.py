import json
import sqlite3
from typing import Any

def connect_db(db_path: str = "books.db") -> sqlite3.Connection:
    """建立並回傳 SQLite 資料庫連線，並設定 row_factory。

    Args:
        db_path: 資料庫檔案路徑，預設為 'books.db'。

    Returns:
        sqlite3.Connection: 已設定 row_factory 的資料庫連線物件。
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_table(conn: sqlite3.Connection) -> None:
    """建立 books 資料表（若尚未存在）。

    Args:
        conn: 資料庫連線物件。
    """
    sql = """
    CREATE TABLE IF NOT EXISTS books (
        seq INTEGER PRIMARY KEY AUTOINCREMENT,
        id TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        price INTEGER NOT NULL CHECK (price > 0),
        borrowed INTEGER NOT NULL DEFAULT 0 CHECK (borrowed IN (0, 1))
    );
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    conn.commit()


def count_books(conn: sqlite3.Connection) -> int:
    """查詢資料表中的書籍總筆數。

    Args:
        conn: 資料庫連線物件。

    Returns:
        int: 書籍總筆數。
    """
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM books")
    row = cursor.fetchone()
    return int(row[0]) if row else 0


def import_initial_books(conn: sqlite3.Connection, json_path: str = "books.json") -> int:
    """從 JSON 檔案讀取初始書籍並整批寫入資料庫。

    Args:
        conn: 資料庫連線物件。
        json_path: 初始書籍 JSON 檔案路徑，預設為 'books.json'。

    Returns:
        int: 成功匯入的書籍筆數。
    """
    with open(json_path, mode="r", encoding="utf-8") as f:
        books_data = json.load(f)

    cursor = conn.cursor()
    sql = """
    INSERT INTO books (id, title, author, price, borrowed)
    VALUES (?, ?, ?, ?, ?)
    """
    try:
        for book in books_data:
            borrowed_val = 1 if book["borrowed"] else 0
            cursor.execute(
                sql,
                (
                    book["id"],
                    book["title"],
                    book["author"],
                    int(book["price"]),
                    borrowed_val,
                ),
            )
        conn.commit()
        return len(books_data)
    except Exception:
        conn.rollback()
        raise


def show_books(rows: list[sqlite3.Row]) -> None:
    """格式化輸出書籍清單（延續期中考 show_books 函式名稱）。

    Args:
        rows: 查詢出來的 sqlite3.Row 書籍清單。
    """
    if not rows:
        print("目前沒有書籍資料")
        return

    print("編號  書籍編號  書名            作者      價格    狀態")
    for idx, row in enumerate(rows, start=1):
        status = "已借出" if row["borrowed"] == 1 else "可借閱"
        print(
            f"{idx:>4}  {row['id']:<8}  {row['title']:<14}  "
            f"{row['author']:<8}  {row['price']:>6,}  {status}"
        )


def get_all_books(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """依新增順序（seq 由小到大）查詢全部書籍。

    Args:
        conn: 資料庫連線物件。

    Returns:
        list[sqlite3.Row]: 所有書籍資料列清單。
    """
    cursor = conn.cursor()
    cursor.execute(
        "SELECT seq, id, title, author, price, borrowed FROM books ORDER BY seq ASC"
    )
    return cursor.fetchall()


def read_books(file_name: str) -> list:
    try:
        with open(file_name, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"錯誤：找不到檔案 '{file_name}'。")
        raise
    except (json.JSONDecodeError, ValueError) as e:
        print(f"錯誤：'{file_name}' 的 JSON 格式無效 ({e})。")
        raise
    except OSError as e:
        print(f"錯誤：讀取檔案時發生系統錯誤 ({e})。")
        raise


def write_books(books: list, file_name: str) -> None:
    try:
        with open(file_name, "w", encoding="utf-8") as f:
            json.dump(books, f, ensure_ascii=False, indent=4)
        print(f"成功匯出 {len(books)} 筆書籍資料至 {file_name}。")
    except OSError as e:
        print(f"錯誤：寫入檔案失敗 ({e})。")


def search_books(books: list, keyword: str) -> list:
    kw = keyword.lower()
    return [book for book in books if kw in book["title"].lower()]


def show_books(books: list) -> None:
    if not books:
        print("目前沒有書籍資料。")
        return

    print(f"{'編號':>4}  {'書籍編號':<8}  {'書名':<14}  {'作者':<8}  {'價格':>6}  {'狀態'}")
    for idx, book in enumerate(books, 1):
        status = "已借出" if book["borrowed"] else "可借閱"
        price_str = f"{book['price']:,}"
        print(
            f"{idx:4d}  {book['id']:<6}  {book['title']:<20}  {book['author']:<8}  {price_str:>4}  {status}"
        )

def book_id_exists(conn: sqlite3.Connection, book_id: str) -> bool:
    """檢查書籍編號是否已存在於資料庫中。

    Args:
        conn: 資料庫連線物件。
        book_id: 欲檢查的書籍編號。

    Returns:
        bool: 若已存在回傳 True，否則回傳 False。
    """
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM books WHERE id = ?", (book_id,))
    return cursor.fetchone() is not None


def add_book_to_db(
    conn: sqlite3.Connection, book_id: str, title: str, author: str, price: int
) -> None:
    """新增一筆書籍資料至資料庫（借閱狀態預設為 0 可借閱）。

    Args:
        conn: 資料庫連線物件。
        book_id: 書籍編號。
        title: 書名。
        author: 作者。
        price: 價格（正整數）。
    """
    cursor = conn.cursor()
    sql = """
    INSERT INTO books (id, title, author, price, borrowed)
    VALUES (?, ?, ?, ?, 0)
    """
    try:
        cursor.execute(sql, (book_id, title, author, price))
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise


def search_books(conn: sqlite3.Connection, keyword: str) -> list[sqlite3.Row]:
    """依書名關鍵字模糊查詢書籍（延續期中考 search_books 名稱）。

    Args:
        conn: 資料庫連線物件。
        keyword: 書名關鍵字。

    Returns:
        list[sqlite3.Row]: 符合條件的書籍資料列清單。
    """
    cursor = conn.cursor()
    pattern = f"%{keyword}%"
    sql = """
    SELECT seq, id, title, author, price, borrowed
    FROM books
    WHERE title LIKE ?
    ORDER BY seq ASC
    """
    cursor.execute(sql, (pattern,))
    return cursor.fetchall()


def toggle_borrow_status(
    conn: sqlite3.Connection, book_id: str
) -> tuple[str, int] | None:
    """切換指定書籍的借閱狀態（0 改為 1，或 1 改為 0）。

    Args:
        conn: 資料庫連線物件。
        book_id: 完整書籍編號（區分大小寫）。

    Returns:
        tuple[str, int] | None: 更新成功回傳 (書名, 新狀態)，查無資料回傳 None。
    """
    cursor = conn.cursor()
    cursor.execute("SELECT title, borrowed FROM books WHERE id = ?", (book_id,))
    row = cursor.fetchone()
    if row is None:
        return None

    new_status = 0 if row["borrowed"] == 1 else 1
    try:
        cursor.execute(
            "UPDATE books SET borrowed = ? WHERE id = ?",
            (new_status, book_id),
        )
        conn.commit()
        return str(row["title"]), new_status
    except sqlite3.Error:
        conn.rollback()
        raise


def get_last_three_books(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """取得最後新增的 3 筆書籍，並保持由較早新增到較晚新增的順序。

    Args:
        conn: 資料庫連線物件。

    Returns:
        list[sqlite3.Row]: 最後最多 3 筆書籍清單。
    """
    cursor = conn.cursor()
    sql = """
    SELECT seq, id, title, author, price, borrowed
    FROM books
    ORDER BY seq DESC
    LIMIT 3
    """
    cursor.execute(sql)
    rows = cursor.fetchall()
    rows.reverse()
    return rows


def get_book_statistics(conn: sqlite3.Connection) -> dict[str, Any]:
    """使用 SQL 聚合函式統計全部書籍數據。

    Args:
        conn: 資料庫連線物件。

    Returns:
        dict[str, Any]: 包含總數、可借閱數、已借出數、價格合計與平均價格的字典。
    """
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*), SUM(price), AVG(price) FROM books")
    total, total_price, avg_price = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) FROM books WHERE borrowed = 0")
    available = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM books WHERE borrowed = 1")
    borrowed = cursor.fetchone()[0]

    return {
        "total": int(total),
        "available": int(available),
        "borrowed": int(borrowed),
        "total_price": int(total_price) if total_price is not None else 0,
        "avg_price": float(avg_price) if avg_price is not None else None,
    }


def write_books(conn: sqlite3.Connection, output_path: str = "output.json") -> int:
    """將資料庫中所有書籍依 seq 順序匯出為 JSON 檔案（延續期中考 write_books 名稱）。

    Args:
        conn: 資料庫連線物件。
        output_path: 輸出 JSON 檔案路徑，預設為 'output.json'。

    Returns:
        int: 匯出的書籍筆數。
    """
    rows = get_all_books(conn)
    export_list = [
        {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "price": row["price"],
            "borrowed": bool(row["borrowed"]),
        }
        for row in rows
    ]

    with open(output_path, mode="w", encoding="utf-8") as f:
        json.dump(export_list, f, ensure_ascii=False, indent=4)

    return len(export_list)