import aiohttp
from config import WC_URL, WC_KEY, WC_SECRET

AUTH = aiohttp.BasicAuth(WC_KEY, WC_SECRET)
BASE = f"{WC_URL}/wp-json/wc/v3"

async def get_products(page=1, per_page=10, category=None, orderby="popularity", order="desc", search=None):
    params = {
        "page": page,
        "per_page": per_page,
        "orderby": orderby,
        "order": order,
        "status": "publish"
    }
    if category:
        params["category"] = category
    if search:
        params["search"] = search

    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE}/products", params=params, auth=AUTH) as r:
            if r.status == 200:
                return await r.json()
            return []

async def get_product(product_id):
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{BASE}/products/{product_id}",
            auth=AUTH,
            timeout=aiohttp.ClientTimeout(total=10)
        ) as r:
            if r.status == 200:
                return await r.json()
            return None

async def get_categories():
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE}/products/categories", params={"per_page": 50, "hide_empty": "true"}, auth=AUTH) as r:
            if r.status == 200:
                return await r.json()
            return []

async def get_order(order_id):
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE}/orders/{order_id}", auth=AUTH) as r:
            if r.status == 200:
                return await r.json()
            return None

async def get_orders_by_phone(phone):
    # Search customer by billing phone
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE}/orders", params={"search": phone, "per_page": 5}, auth=AUTH) as r:
            if r.status == 200:
                return await r.json()
            return []

async def create_order(first_name, last_name, phone, email, address, city, items, note=""):
    """
    items = [{"product_id": 123, "quantity": 1}]
    """
    payload = {
        "payment_method": "zarinpal",
        "payment_method_title": "درگاه پرداخت زرین‌پال",
        "set_paid": False,
        "status": "pending",
        "billing": {
            "first_name": first_name,
            "last_name": last_name,
            "phone": phone,
            "email": email or "",
            "address_1": address,
            "city": city,
            "country": "IR"
        },
        "shipping": {
            "first_name": first_name,
            "last_name": last_name,
            "address_1": address,
            "city": city,
            "country": "IR"
        },
        "line_items": items,
        "customer_note": note
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(f"{BASE}/orders", json=payload, auth=AUTH) as r:
            if r.status == 201:
                return await r.json()
            text = await r.text()
            print(f"Create order error: {text}")
            return None

async def update_order_status(order_id, status, note=""):
    payload = {"status": status}
    if note:
        payload["customer_note"] = note
    async with aiohttp.ClientSession() as session:
        async with session.put(f"{BASE}/orders/{order_id}", json=payload, auth=AUTH) as r:
            if r.status == 200:
                return await r.json()
            return None

async def get_product_variations(product_id):
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{BASE}/products/{product_id}/variations",
            params={"per_page": 20},
            auth=AUTH
        ) as r:
            if r.status == 200:
                return await r.json()
            return []

async def get_bestsellers(count=4):
    return await get_products(per_page=count, orderby="popularity")

async def get_all_site_content():
    """برای AI: اطلاعات فشرده محصولات"""
    import re
    products = await get_products(per_page=100)
    categories = await get_categories()

    lines = ["=== دسته‌بندی‌ها ==="]
    for cat in categories:
        name = re.sub('<[^<]+?>', '', str(cat['name'])).strip()
        lines.append(f"- {name}")

    lines.append("\n=== محصولات ===")
    for p in products:
        # پاک‌سازی کامل HTML از اسم محصول
        name = re.sub('<[^<]+?>', '', str(p.get('name', ''))).strip()
        price = format_price(p.get('price', '0'))
        stock = "موجود" if p.get('in_stock') else "ناموجود"
        link = str(p.get('permalink', f"https://aryax.art/?p={p['id']}"))
        lines.append(
            f"[ID:{p['id']}] {name} | {price} | {stock} | {link}"
        )

    return "\n".join(lines)

def format_price(price):
    try:
        return f"{int(float(price)):,} تومان"
    except:
        return f"{price} تومان"

def order_status_fa(status):
    statuses = {
        "pending": "⏳ در انتظار پرداخت",
        "processing": "🔄 در حال پردازش",
        "on-hold": "⏸ معلق",
        "completed": "✅ تکمیل شده",
        "cancelled": "❌ لغو شده",
        "refunded": "↩️ بازگشت داده شده",
        "failed": "❌ ناموفق",
    }
    return statuses.get(status, status)