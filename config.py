import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WC_URL = os.getenv("WC_URL", "https://aryax.art")
WC_KEY = os.getenv("WC_KEY")
WC_SECRET = os.getenv("WC_SECRET")
AVALAI_API_KEY = os.getenv("AVALAI_API_KEY")
ZIBAL_MERCHANT = os.getenv("ZIBAL_MERCHANT")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))
CALLBACK_URL = os.getenv("CALLBACK_URL", "https://example.com")
SMSIR_API_KEY = os.getenv("SMSIR_API_KEY")
SMSIR_PATTERN_CODE = int(os.getenv("SMSIR_PATTERN_CODE", "0"))

SHOP_NAME = "آریاکس"
PHONE = "+985632017323"
EMAIL = "info@aryax.art"
INSTAGRAM = "aryax.art"
TELEGRAM_CHANNEL = "aryax_ir"
SAMPLE_CHANNEL = "nemone_kar_aryax"
GOOGLE_MAP = "https://maps.app.goo.gl/MyQiommTFoHw77x8A"
ADDRESS = "خراسان جنوبی، بیرجند، محله رحیم‌آباد، خیابان ۲۲ بهمن، کوچه ۲۲ بهمن ۷ (۱۳ آبان ۸)، پلاک ۲۷"
WORK_HOURS = "همه روزه به جز جمعه‌ها، از ساعت ۸ الی ۱۵"