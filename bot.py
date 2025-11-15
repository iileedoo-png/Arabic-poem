import os
import json
from difflib import SequenceMatcher
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    CommandHandler,
    ContextTypes,
    filters,
)
from openai import OpenAI

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

# Load poems database
with open("poems.json", "r", encoding="utf-8") as f:
    POEMS = json.load(f)

# Local fuzzy search
def find_poem_by_verse(verse):
    best_match = None
    best_score = 0.0
    for poem in POEMS:
        for v in poem["verses"]:
            score = SequenceMatcher(None, verse.strip(), v.strip()).ratio()
            if score > best_score:
                best_score = score
                best_match = poem
    if best_score > 0.55:
        return best_match
    return None

# AI-powered fallback
def ai_identify_poem(verse):
    prompt = f"""
أنت خبير في الشعر العربي.
مهمتك:
1. تحديد اسم القصيدة إن أمكن.
2. اسم الشاعر.
3. نص القصيدة الكامل (إن وجد).
4. نبذة مختصرة عن الشاعر.
5. شرح للبيت أو سياقه.

البيت:
"{verse}"

إذا لم تكن متأكدًا، أعط أفضل احتمال.
"""
    response = client.responses.create(
        model="gpt-4.1",
        input=prompt
    )
    return response.output_text

# Handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً! أرسل لي أي بيت شعر، وسأعطيك القصيدة، والسياق، والشاعر."
    )

async def handle_verse(update: Update, context: ContextTypes.DEFAULT_TYPE):
    verse = update.message.text.strip()
    # Try local match first
    poem = find_poem_by_verse(verse)
    if poem:
        full_poem = "\n".join(poem["verses"])
        reply = f"""
📜 *{poem['poem_title']}*
بقلم: *{poem['poet']}*

📖 *القصيدة كاملة:*
{full_poem}

ℹ️ *السياق:*
{poem['context']}

👤 *نبذة عن الشاعر:*
{poem['bio']}
"""
        await update.message.reply_markdown(reply)
        return
    # AI fallback
    await update.message.reply_text("لم أجد البيت في قاعدة البيانات. أحاول باستخدام الذكاء الاصطناعي…")
    ai_result = ai_identify_poem(verse)
    await update.message.reply_text(ai_result)

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_verse))
    print("Bot running with AI…")
    app.run_polling()

if __name__ == "__main__":
    main()
