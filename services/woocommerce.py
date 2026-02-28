import aiohttp
import logging
from config import WC_URL, WC_KEY, WC_SECRET

BASE = f"{WC_URL}/wp-json/wc/v3"

HEADERS = {
    "User-Agent": "AryaxBot/1.0 (WooCommerce API Client)"
}

def get_auth():
    return aiohttp.BasicAuth(WC_KEY, WC_SECRET)

def get_session():
    return aiohttp.ClientSession(headers=HEADERS)

async def get_products(page=1, per_page=10, category=None, orderby="popularity", order="desc", search=None):
    url = f"{BASE}/products?consumer_key={WC_KEY}&consumer_secret={WC_SECRET}"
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

    for attempt in range(2):
        try:
            async with get_session() as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                    if r.status == 200:
                        return await r.json()
                    else:
                        text = await r.text()
                        logging.error(f"WC get_products error {r.status}: {text[:200]}")
                        return []
        except Exception as e:
            logging.error(f"WC get_products attempt {attempt+1} failed: {type(e).__name__}: {e}")
            if attempt < 1:
                import asyncio
                await asyncio.sleep(2)
    return []

async def get_product(product_id):
    try:
        async with get_session() as session:
            async with session.get(f"{BASE}/products/{product_id}", auth=get_auth()) as r:
                if r.status == 200:
                    return await r.json()
                else:
                    text = await r.text()
                    logging.error(f"WC get_product error {r.status}: {text[:200]}")
                    return None
    except Exception as e:
        logging.error(f"WC get_product exception: {e}")
        return None

async def get_categories():
    try:
        async with get_session() as session:
            async with session.get(
                f"{BASE}/products/categories",
                params={"per_page": 50, "hide_empty": "true"},
                auth=get_auth()
            ) as r:
                if r.status == 200:
                    return await r.json()
                else:
                    text = await r.text()
                    logging.error(f"WC get_categories error {r.status}: {text[:200]}")
                    return []
    except Exception as e:
        logging.error(f"WC get_categories exception: {e}")
        return []

async def get_order(order_id):
    # استفاده از consumer_key/secret توی URL به جای Basic Auth (دور زدن بعضی فایروال‌ها)
    url = f"{BASE}/orders/{order_id}?consumer_key={WC_KEY}&consumer_secret={WC_SECRET}"
    for attempt in range(2):
        try:
            async with get_session() as session:
                async with session.get(
                    url,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as r:
                    if r.status == 200:
                        return await r.json()
                    text = await r.text()
                    logging.error(f"WC get_order error {r.status}: {text[:200]}")
                    return None
        except Exception as e:
            logging.error(f"WC get_order attempt {attempt+1} failed: {type(e).__name__}: {e}")
            if attempt < 1:
                import asyncio
                await asyncio.sleep(2)
    return None

async def get_orders_by_phone(phone):
    try:
        async with get_session() as session:
            async with session.get(
                f"{BASE}/orders",
                params={"search": phone, "per_page": 5},
                auth=get_auth()
            ) as r:
                if r.status == 200:
                    return await r.json()
                return []
    except Exception as e:
        logging.error(f"WC get_orders_by_phone exception: {e}")
        return []

async def update_order_status(order_id, status, transaction_id=""):
    payload = {
        "status": status,
        "transaction_id": str(transaction_id)
    }
    try:
        async with get_session() as session:
            async with session.put(f"{BASE}/orders/{order_id}", json=payload, auth=get_auth()) as r:
                if r.status == 200:
                    return await r.json()
                return None
    except Exception as e:
        logging.error(f"WC update_order_status exception: {e}")
        return None

async def create_order(first_name, last_name, phone, email, address, city, items, note=""):
    payload = {
        "payment_method": "zibal",
        "payment_method_title": "درگاه پرداخت زیبال",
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
    try:
        async with get_session() as session:
            async with session.post(f"{BASE}/orders", json=payload, auth=get_auth()) as r:
                if r.status == 201:
                    return await r.json()
                text = await r.text()
                logging.error(f"WC create_order error {r.status}: {text[:200]}")
                return None
    except Exception as e:
        logging.error(f"WC create_order exception: {e}")
        return None

async def get_bestsellers(count=4):
    return await get_products(per_page=count, orderby="popularity")

async def get_all_site_content():
    products = await get_products(per_page=4)
    categories = await get_categories()

    logging.info(f"WC: {len(products)} products, {len(categories)} categories fetched")

    content = "اطلاعات فروشگاه آریاکس:\n\n"
    content += "دسته‌بندی‌ها:\n"
    for cat in categories:
        content += f"- {cat['name']}\n"

    content += "\nمحصولات:\n"
    for p in products:
        price = p.get('price', '0')
        content += f"- {p['name']} | قیمت: {price} تومان | وضعیت: {'موجود' if p.get('stock_status') == 'instock' else 'ناموجود'}\n"

    return content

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
        "wc-sfp": "🖨 ارسال شده برای چاپ",
        "wc-ur": "🔍 در حال پیگیری",
    }
    return statuses.get(status, status)

async def get_product_variations(product_id):
    """دریافت variations یک محصول متغیر"""
    try:
        async with get_session() as session:
            async with session.get(
                f"{BASE}/products/{product_id}/variations",
                params={"per_page": 20},
                auth=get_auth()
            ) as r:
                if r.status == 200:
                    data = await r.json()
                    result = []
                    for v in data:
                        size_label = ""
                        for attr in v.get('attributes', []):
                            if 'اندازه' in attr.get('name', '') or 'size' in attr.get('name', '').lower() or 'ابعاد' in attr.get('name', ''):
                                size_label = attr.get('option', '')
                                break
                        if not size_label and v.get('attributes'):
                            size_label = v['attributes'][0].get('option', '')
                        result.append({
                            "id": str(v['id']),
                            "price": v.get('price', '0'),
                            "size_label": size_label,
                            "in_stock": v.get('stock_status') == 'instock',
                            "purchasable": v.get('purchasable', False)
                        })
                    return result
                return []
    except Exception as e:
        logging.error(f"WC get_variations exception: {e}")
        return []