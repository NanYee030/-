import json
import sqlite3
import sys
from pkg import book_tools

def menu() -> None:
    """顯示主選單。"""
    print("\n--- 簡易書籍管理系統 ---")
    print("1. 顯示全部書籍")
    print("2. 新增書籍")
    print("3. 查詢書籍")
    print("4. 變更借閱狀態")
    print("5. 顯示最後 3 筆書籍與統計")
    print("6. 匯出書籍資料")
    print("7. 離開系統")
    print("------------------------")

def add_book(conn: sqlite3.Connection) -> None:
    """處理選項 2：新增書籍至資料庫。"""
    while True:
        book_id = input("請輸入書籍編號：").strip()
        if not book_id:
            print("書籍編號不可為空，請重新輸入。")
            continue
        try:
            if book_tools.book_id_exists(conn, book_id):
                print("書籍編號已存在，請重新輸入。")
                continue
        except sqlite3.Error as e:
            print(f"檢查書籍編號時發生資料庫錯誤：{e}")
            return
        break

    while True:
        title = input("請輸入書名：").strip()
        if not title:
            print("書名不可為空，請重新輸入。")
            continue
        break

    while True:
        author = input("請輸入作者：").strip()
        if not author:
            print("作者不可為空，請重新輸入。")
            continue
        break

    while True:
        price_input = input("請輸入價格：").strip()
        try:
            price = int(price_input)
            if price <= 0:
                print("價格須為大於 0 的整數，請重新輸入。")
                continue
            break
        except ValueError:
            print("價格須為大於 0 的整數，請重新輸入。")

    try:
        book_tools.add_book_to_db(conn, book_id, title, author, price)
        print("新增成功。")
    except sqlite3.IntegrityError:
        print("新增失敗：書籍編號重複或違反資料表約束。")
    except sqlite3.Error as e:
        print(f"新增書籍失敗：{e}")

def query_books(conn: sqlite3.Connection) -> None:
    """處理選項 3：依書名關鍵字查詢書籍。"""
    while True:
        keyword = input("請輸入書名關鍵字：").strip()
        if not keyword:
            print("關鍵字不可為空，請重新輸入。")
            continue
        break

    try:
        results = book_tools.search_books(conn, keyword)
        if not results:
            print("查無符合的書籍")
        else:
            print("\n--- 查詢結果 ---")
            book_tools.show_books(results)
    except sqlite3.Error as e:
        print(f"查詢書籍失敗：{e}")

def borrow_status(conn: sqlite3.Connection) -> None:
    """處理選項 4：變更借閱狀態。"""
    book_id = input("請輸入書籍編號：").strip()
    if not book_id:
        print("查無此書籍編號")
        return

    try:
        result = book_tools.toggle_borrow_status(conn, book_id)
        if result is None:
            print("查無此書籍編號")
            return

        title, new_status_val = result
        new_status = "已借出" if new_status_val == 1 else "可借閱"
        print(f"「{title}」的狀態已變更為：{new_status}")
    except sqlite3.Error as e:
        print(f"更新借閱狀態失敗：{e}")

def show_last_three_and_stats(conn: sqlite3.Connection) -> None:
    """處理選項 5：顯示最後 3 筆書籍與統計。"""
    try:
        stats = book_tools.get_book_statistics(conn)
        if stats["total"] == 0:
            print("目前沒有書籍資料")
            return

        print("\n--- 最後 3 筆書籍 ---")
        last_three = book_tools.get_last_three_books(conn)
        book_tools.show_books(last_three)

        print("\n--- 書籍統計 ---")
        print(f"書籍總數：{stats['total']}")
        print(f"可借閱：{stats['available']}")
        print(f"已借出：{stats['borrowed']}")
        print(f"價格合計：{stats['total_price']:,} 元")
        print(f"平均價格：{stats['avg_price']:.2f} 元")
    except sqlite3.Error as e:
        print(f"查詢統計資料失敗：{e}")

def main() -> None:
    """系統主進入點。"""
    conn: sqlite3.Connection | None = None
    try:
        conn = book_tools.connect_db("books.db")
        book_tools.init_table(conn)
        if book_tools.count_books(conn) == 0:
            imported_count = book_tools.import_initial_books(conn, "books.json")
            print(f"已匯入 {imported_count} 筆初始書籍資料。")
    except FileNotFoundError:
        print("啟動失敗：找不到初始資料檔案 books.json。")
        if conn is not None:
            conn.close()
        sys.exit(1)
    except json.JSONDecodeError:
        print("啟動失敗：books.json 語法格式錯誤。")
        if conn is not None:
            conn.close()
        sys.exit(1)
    except OSError as e:
        print(f"啟動失敗：讀取檔案失敗（{e}）。")
        if conn is not None:
            conn.close()
        sys.exit(1)
    except sqlite3.Error as e:
        print(f"啟動失敗：資料庫連線或匯入失敗（{e}）。")
        if conn is not None:
            conn.close()
        sys.exit(1)

    try:
        while True:
            menu()
            choice = input("請選擇功能：").strip()

            if choice == "1":
                try:
                    all_books = book_tools.get_all_books(conn)
                    if not all_books:
                        print("目前沒有書籍資料")
                    else:
                        print("\n--- 全部書籍 ---")
                        book_tools.show_books(all_books)
                except sqlite3.Error as e:
                    print(f"查詢全部書籍失敗：{e}")
            elif choice == "2":
                add_book(conn)
            elif choice == "3":
                query_books(conn)
            elif choice == "4":
                borrow_status(conn)
            elif choice == "5":
                show_last_three_and_stats(conn)
            elif choice == "6":
                try:
                    exported = book_tools.write_books(conn, "output.json")
                    print(f"已匯出 {exported} 筆書籍資料至 output.json。")
                except (sqlite3.Error, OSError) as e:
                    print(f"匯出書籍資料失敗：{e}")
            elif choice == "7":
                print("系統已退出。")
                break
            else:
                print("無效的選項，請輸入 1 ~ 7 之間的數字。")
    finally:
        if conn is not None:
            conn.close()

if __name__ == "__main__":
    main()