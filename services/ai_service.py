import aiohttp
import time
import logging
from config import AVALAI_API_KEY
from services.woocommerce import get_all_site_content

SYSTEM_PROMPT = """تو دستیار هوشمند فروشگاه آریاکس هستی. آریاکس فروشگاه تخصصی تابلو شاسی، موزیکال و دیواری در بیرجند است.

قوانین:
- از اطلاعات محصولات ارسال‌شده استفاده کن و قیمت‌ها را مستقیم بگو
- برای پیگیری سفارش بگو: از منوی ربات گزینه پیگیری سفارش را بزن
- همیشه فارسی، کوتاه و مفید جواب بده
- فقط وقتی واقعاً جواب نداری بگو با پشتیبانی تماس بگیرید

تماس: 05632017323 | info@aryax.art | ساعت کاری: همه روزه به جز جمعه ۸-۱۵"""

PRODUCT_KEYWORDS = [
    "تابلو", "قیمت", "محصول", "خرید", "موجود", "ارزان", "گران",
    "شاسی", "موزیکال", "دیواری", "اندازه", "ابعاد", "طرح",
    "چند", "تومان", "هزینه", "معرفی", "بگو", "داری", "دارید",
    "نمونه", "کد", "سایز", "فروش", "رندوم", "مثال"
]

_site_content_cache = None
_cache_time = 0
CACHE_TTL = 3600

async def get_site_context():
    global _site_content_cache, _cache_time
    try:
        if not _site_content_cache or time.time() - _cache_time > CACHE_TTL:
            content = await get_all_site_content()
            logging.info(f"Site content loaded: {len(content)} chars")
            _site_content_cache = content
            _cache_time = time.time()
        return _site_content_cache
    except Exception as e:
        logging.error(f"خطا در دریافت اطلاعات سایت: {e}")
        return None

def filter_relevant_products(site_context: str, user_message: str) -> str:
    """فقط محصولات مرتبط با سوال کاربر رو برمیگردونه"""
    lines = site_context.split('\n')
    
    # کلمات کلیدی از سوال کاربر
    msg_words = set(user_message.replace('،', ' ').replace('؟', ' ').split())
    
    # هدر و دسته‌بندی‌ها رو نگه دار
    header_lines = []
    product_lines = []
    in_products = False
    
    for line in lines:
        if line.startswith('محصولات:'):
            in_products = True
            header_lines.append(line)
            continue
        if not in_products:
            header_lines.append(line)
            continue
        
        # اگه محصول مربوطه یا سوال کلی هست اضافه کن
        if any(word in line for word in msg_words if len(word) > 2):
            product_lines.append(line)
    
    # اگه هیچ محصول مرتبطی پیدا نشد، اول 5 محصول رو بفرست
    if not product_lines:
        all_products = [l for l in lines if l.startswith('- ')]
        product_lines = all_products[:5]
    
    result = '\n'.join(header_lines) + '\n' + '\n'.join(product_lines)
    logging.info(f"Filtered context: {len(result)} chars (from {len(site_context)})")
    return result

def needs_product_context(message: str) -> bool:
    message_lower = message.lower()
    return any(keyword in message_lower for keyword in PRODUCT_KEYWORDS)

async def ask_ai(user_message: str, conversation_history: list = None) -> str:
    try:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        if conversation_history:
            messages.extend(conversation_history[-4:])  # فقط 4 پیام آخر

        if needs_product_context(user_message):
            site_context = await get_site_context()
            if site_context:
                # فقط محصولات مرتبط رو بفرست
                relevant_context = filter_relevant_products(site_context, user_message)
                user_content = f"محصولات فروشگاه:\n{relevant_context}\n\nسوال: {user_message}"
            else:
                user_content = user_message
        else:
            user_content = user_message

        messages.append({"role": "user", "content": user_content})

        headers = {
            "Authorization": f"Bearer {AVALAI_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "gpt-4o-mini",
            "messages": messages,
            "max_tokens": 350
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.avalai.ir/v1/chat/completions",
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as r:
                if r.status == 200:
                    data = await r.json()
                    return data["choices"][0]["message"]["content"]
                else:
                    error_text = await r.text()
                    logging.error(f"Avalai API error {r.status}: {error_text}")
                    return "متأسفم، در حال حاضر نمی‌توانم پاسخ دهم. لطفاً با پشتیبانی تماس بگیرید."
    except Exception as e:
        logging.error(f"AI Error: {e}")
        return "متأسفم، در حال حاضر نمی‌توانم پاسخ دهم. لطفاً با پشتیبانی تماس بگیرید."