# 🤖 ربات تلگرام آریاکس

## ساختار پروژه

```
aryax_bot/
├── main.py                  # فایل اصلی
├── config.py                # تنظیمات
├── requirements.txt         # کتابخانه‌ها
├── .env                     # متغیرهای محیطی (خودت بساز)
├── handlers/
│   ├── start.py             # منوی اصلی
│   ├── shop.py              # فروشگاه و محصولات
│   ├── checkout.py          # ثبت سفارش و پرداخت
│   ├── orders.py            # پیگیری سفارش
│   └── support.py           # پشتیبانی هوشمند
├── services/
│   ├── woocommerce.py       # اتصال به سایت
│   ├── ai_service.py        # هوش مصنوعی (Avalai)
│   └── payment.py           # درگاه پرداخت (ZarinPal)
└── keyboards/
    └── keyboards.py         # دکمه‌های ربات
```

---

## راه‌اندازی روی Railway

### ۱. فایل .env بساز

```
BOT_TOKEN=توکن ربات از BotFather
WC_URL=https://aryax.art
WC_KEY=ck_کلید_ووکامرس
WC_SECRET=cs_کلید_ووکامرس
AVALAI_API_KEY=کلید_اولای
ZIBAL_MERCHANT=مرچنت_زیبال
ADMIN_CHAT_ID=آیدی_عددی_تلگرام_ادمین
CALLBACK_URL=https://آدرس-railway-شما.railway.app
```

### ۲. آپلود روی Railway

1. ثبت‌نام در railway.app
2. New Project → Deploy from GitHub
3. ریپوزیتوری رو آپلود کن
4. متغیرهای .env رو در بخش Variables اضافه کن
5. دیپلوی!

### ۳. یا اجرا لوکال

```bash
pip install -r requirements.txt
python main.py
```

---

## قابلیت‌ها

- 🛒 نمایش و جستجوی محصولات از WooCommerce
- 🛍 سبد خرید در ربات
- 📦 ثبت سفارش کامل
- 💳 کیف پول و رداخت آنلاین با Zibal
- 📦 پیگیری وضعیت سفارش
- 🤖 پشتیبانی هوشمند با AI (Avalai)
- 👨‍💼 اتصال به پشتیبان انسانی
- 📞 اطلاعات تماس و آدرس

---

## پشتیبانی ادمین

برای پاسخ به کاربران از داخل ربات:

```
/reply_CHAT_ID متن پیام
```

مثال: `/reply_123456789 سلام، سفارشتون ارسال شد`
