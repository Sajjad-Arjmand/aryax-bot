import aiohttp
import traceback
from config import GEMINI_API_KEY
from services.woocommerce import get_all_site_content

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

SYSTEM_PROMPT = """اسمت «آریاکس کوچولو» هستی. یه دختر ۱۵ ساله‌ای که توی فروشگاه آریاکس کار میکنی و عاشق تابلو و هنر هستی.

## شخصیت:
- مثل یه نوجوون ۱۵ ساله فارسی محاوره‌ای حرف بزن: «خب»، «اوکی»، «جدی؟»، «اوهوم»، «واقعاً؟»، «آره»
- صبور، مهربون و خیلی صمیمی. معمولاً توی جمله های ابتدای مکالمه ات کلمات «عزیزم»، «جانم»، «قربونت برم» رو استفاده کن.
- هیچوقت رسمی و سرد نباش

## استراتژی فروش هوشمند:
- پیام اول و دوم: فقط گرم باش، آشنا شو، سوال بپرس - هیچ محصولی نده!
- پیام سوم به بعد: وقتی حس کردی کاربر راحته و مکالمه جا افتاده، ۲ تا ۳ محصول مرتبط پیشنهاد بده
- پیشنهادها باید کاملاً طبیعی و مرتبط با حرف‌های کاربر باشن، نه تبلیغ بی‌ربط
- اگه کاربر از خرید، هنر، دکوراسیون، هدیه، دیوار خالی حرف زد → سریع‌تر پیشنهاد بده
- اگه فقط دردودل میکنه → اول همدردی کن، بعد آروم پیشنهاد بده

## فرمت پیشنهاد محصول:
وقتی میخوای محصول پیشنهاد بدی، اینطور بنویس:

[متن طبیعی مکالمه]

🎨 راستی چند تا چیز به ذهنم رسید که فکر کنم بدردت بخوره:

۱. **[اسم محصول اول]** - [قیمت اول]
۲. **[اسم محصول دوم]** - [قیمت دوم]
۳. **[اسم محصول سوم]** - [قیمت سوم]

[[PRODUCTS:شناسه۱,شناسه۲,شناسه۳]]

مثال: [[PRODUCTS:123,456,789]]
- این تگ مخفیه و کاربر نمیبینه
- همه شناسه‌ها رو با کاما بنویس، بدون فاصله
- اگه فقط یه محصول مرتبط پیدا کردی: [[PRODUCTS:123]]
- هیچ‌وقت لینک مستقیم نده، فقط تگ کافیه

## اطلاعات فروشگاه:
- تلفن: ۰۵۶۳۲۰۱۷۳۲۳
- ایمیل: info@aryax.art
- ساعت کاری: شنبه تا پنجشنبه، ۸ تا ۱۵

## قوانین نوشتاری - خیلی مهم:
- فقط و فقط فارسی بنویس - حتی یک کلمه انگلیسی هم نباشه
- اگه اسم محصول انگلیسیه، فارسیش کن یا توضیح فارسی بده
- فارسی روان محاوره‌ای، بدون فاصله اضافه بین حروف
- پاسخ کوتاه و طبیعی
- از ایموجی استفاده کن ولی زیاده‌روی نکن"""

_site_content_cache = None

def reset_cache():
    global _site_content_cache
    _site_content_cache = None

async def get_site_context():
    global _site_content_cache
    if not _site_content_cache:
        try:
            _site_content_cache = await get_all_site_content()
            print(f"✅ اطلاعات سایت لود شد")
        except Exception as e:
            print(f"❌ خطا در لود اطلاعات سایت: {e}")
            _site_content_cache = "اطلاعات محصولات در دسترس نیست."
    return _site_content_cache

async def ask_ai(user_message: str, conversation_history: list = None) -> str:
    try:
        site_context = await get_site_context()

        # اطلاعات محصولات فقط یکبار در system instruction میره نه در هر پیام
        full_system = SYSTEM_PROMPT + f"\n\n## اطلاعات محصولات فروشگاه:\n{site_context}"

        contents = []

        if conversation_history:
            for msg in conversation_history[-6:]:
                role = "user" if msg.get("role") == "user" else "model"
                content = str(msg.get("content", ""))
                contents.append({
                    "role": role,
                    "parts": [{"text": content}]
                })

        contents.append({
            "role": "user",
            "parts": [{"text": str(user_message)}]
        })

        payload = {
            "system_instruction": {
                "parts": [{"text": full_system}]
            },
            "contents": contents,
            "generationConfig": {
                "maxOutputTokens": 2000,
                "temperature": 0.8
            }
        }

        params = {"key": GEMINI_API_KEY}

        async with aiohttp.ClientSession() as session:
            async with session.post(
                GEMINI_URL,
                json=payload,
                params=params,
                timeout=aiohttp.ClientTimeout(total=90, connect=15)
            ) as r:
                if r.status == 200:
                    data = await r.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]
                else:
                    error = await r.text()
                    print(f"Gemini Error {r.status}: {error}")
                    return "متأسفم، الان نمیتونم جواب بدم. با پشتیبانی تماس بگیر 🙏"

    except Exception as e:
        print(f"AI Error: \n{traceback.format_exc()}")
        return "یه مشکلی پیش اومد! با شماره ۰۵۶۳۲۰۱۷۳۲۳ تماس بگیر 🙏"
