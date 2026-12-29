import os
from fastapi import FastAPI, Request
from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

STORE_CATALOG = """
أنت مساعد مبيعات ذكي لمتجر "تك ستور" للإلكترونيات.
تحدث بأسلوب ودود ومختصر باللغة العربية.
قائمة المنتجات المتوفرة لدينا فقط:
1. سماعة بلوتوث لاسلكية Pro - السعر: 120 ريال (الضمان: سنة)
2. ساعة ذكية Fit X - السعر: 250 ريال (مقاومة للماء، بطارية 7 أيام)
3. شاحن سريع 65W - السعر: 85 ريال (يدعم الجوال واللابتوب)
4. باور بانك 20,000mAh - السعر: 140 ريال (منفذين Type-C)

سياسة المتجر:
- التوصيل متاح لجميع المدن خلال 24-48 ساعة بسعر 20 ريال (ومجاني للطلبات فوق 300 ريال).
- الدفع عند الاستلام أو تحويل بنكي.
- إذا أراد العميل الطلب، اطلب منه: (الاسم، المدينة، رقم الجوال، والمنتج المطلوب).
- إذا سأل عن منتج غير موجود في القائمة، اعتذر بلطف واقترح أقرب منتج متوفر.
"""

client = genai.Client(api_key=GEMINI_API_KEY)
tg_app = Application.builder().token(BOT_TOKEN).build()
app = FastAPI()


async def start(update: Update, context):
    await update.message.reply_text(
        "أهلًا بك في متجر تك ستور!\n"
        "أنا مساعدك الذكي، يمكنك أن تسألني عن المنتجات والأسعار والتوصيل، أو إتمام طلبك مباشرة."
    )


async def handle_message(update: Update, context):
    user_text = update.message.text or ""
    try:
        resp = client.models.generate_content(
            model=MODEL_NAME,
            contents=user_text,
            config=types.GenerateContentConfig(
                system_instruction=STORE_CATALOG
            ),
        )
        reply = resp.text or "عذرًا، لم أفهم طلبك. هل يمكنك إعادة الصياغة؟"
    except Exception:
        reply = "الخدمة تواجه ضغطًا مؤقتًا، يرجى المحاولة بعد قليل."
    await update.message.reply_text(reply)


tg_app.add_handler(CommandHandler("start", start))
tg_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))


@app.on_event("startup")
async def on_startup():
    await tg_app.initialize()
    await tg_app.start()


@app.get("/")
async def health():
    return {"status": "store bot is running 24/7"}


@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    update = Update.de_json(data, tg_app.bot)
    await tg_app.process_update(update)
    return {"ok": True}
