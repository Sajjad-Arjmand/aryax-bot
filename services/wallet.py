import aiosqlite
import logging
import os

# مسیر نسبی - کنار همین فایل‌ها ذخیره میشه
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wallet.db")

async def init_db():
    """ساخت جداول دیتابیس"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS wallets (
                user_id INTEGER PRIMARY KEY,
                cash REAL DEFAULT 0,
                credit REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL,
                type TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS withdrawals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL,
                card_number TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def get_wallet(user_id: int) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT cash, credit FROM wallets WHERE user_id=?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return {"cash": row[0], "credit": row[1]}
            return {"cash": 0.0, "credit": 0.0}

async def add_cash(user_id: int, amount: float, description: str = "شارژ کیف پول"):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO wallets (user_id, cash) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET cash = cash + ?
        """, (user_id, amount, amount))
        await db.execute(
            "INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, 'cash', ?)",
            (user_id, amount, description)
        )
        await db.commit()

async def add_credit(user_id: int, amount: float, description: str = "اعتبار هدیه"):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO wallets (user_id, credit) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET credit = credit + ?
        """, (user_id, amount, amount))
        await db.execute(
            "INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, 'credit', ?)",
            (user_id, amount, description)
        )
        await db.commit()

async def deduct_wallet(user_id: int, amount: float) -> bool:
    """کسر از کیف پول - اول اعتباری بعد نقدی"""
    wallet = await get_wallet(user_id)
    total = wallet["cash"] + wallet["credit"]
    if total < amount:
        return False
    async with aiosqlite.connect(DB_PATH) as db:
        credit_use = min(wallet["credit"], amount)
        cash_use = amount - credit_use
        await db.execute("""
            UPDATE wallets SET cash = cash - ?, credit = credit - ? WHERE user_id = ?
        """, (cash_use, credit_use, user_id))
        await db.execute(
            "INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, 'deduct', ?)",
            (user_id, -amount, "پرداخت سفارش")
        )
        await db.commit()
    return True

async def request_withdrawal(user_id: int, amount: float, card_number: str) -> bool:
    wallet = await get_wallet(user_id)
    if wallet["cash"] < amount:
        return False
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE wallets SET cash = cash - ? WHERE user_id = ?
        """, (amount, user_id))
        await db.execute(
            "INSERT INTO withdrawals (user_id, amount, card_number) VALUES (?, ?, ?)",
            (user_id, amount, card_number)
        )
        await db.execute(
            "INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, 'withdrawal', ?)",
            (user_id, -amount, f"درخواست برداشت به کارت {card_number[-4:]}")
        )
        await db.commit()
    return True

async def get_transactions(user_id: int, limit: int = 10) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT amount, type, description, created_at 
            FROM transactions WHERE user_id=? 
            ORDER BY created_at DESC LIMIT ?
        """, (user_id, limit)) as cursor:
            rows = await cursor.fetchall()
            return [{"amount": r[0], "type": r[1], "description": r[2], "date": r[3][:10]} for r in rows]