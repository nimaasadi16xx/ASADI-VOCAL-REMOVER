import os
import asyncio
import subprocess
import logging
import shutil

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

BOT_TOKEN = "9171049556:AAGKdAr7bGBa2eCfEohGv7skY7usNW62Qq8"

logging.basicConfig(level=logging.INFO)

DOWNLOAD_DIR = "downloads"
OUTPUT_DIR = "separated"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎧 به ASADI VOCAL REMOVER خوش آمدید!\n\n"
        "فایل MP3 خود را ارسال کنید تا نسخه بی‌کلام آن ساخته شود."
    )


async def process_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):

    file = update.message.audio

    if not file:
        await update.message.reply_text("❌ لطفاً فایل صوتی ارسال کنید.")
        return

    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    msg = await update.message.reply_text(
        "⏳ فایل دریافت شد. در حال پردازش..."
    )

    input_path = os.path.join(DOWNLOAD_DIR, f"{update.effective_user.id}.mp3")

    try:
        tg_file = await context.bot.get_file(file.file_id)
        await tg_file.download_to_drive(input_path)

        result = subprocess.run(
            [
                "python", "-m", "demucs",
                "--two-stems=vocals",
                "-n", "htdemucs",
                "-o", OUTPUT_DIR,
                input_path
            ],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            logging.error(result.stderr)
            await msg.edit_text("❌ پردازش آهنگ ناموفق بود.")
            return

        instrumental = os.path.join(
            OUTPUT_DIR,
            "htdemucs",
            os.path.splitext(os.path.basename(input_path))[0],
            "no_vocals.wav"
        )

        if not os.path.exists(instrumental):
            await msg.edit_text("❌ فایل خروجی پیدا نشد.")
            return

        mp3_path = input_path.replace(".mp3", "_instrumental.mp3")

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", instrumental,
                "-codec:a", "libmp3lame",
                "-b:a", "192k",
                mp3_path
            ],
            check=True,
            capture_output=True
        )

        await msg.edit_text("✅ آهنگ آماده شد! در حال ارسال...")

        with open(mp3_path, "rb") as audio:
            await update.message.reply_audio(
                audio=audio,
                title="ASADI Instrumental"
            )

    except Exception:
        logging.exception("Processing failed")
        await msg.edit_text("❌ خطایی هنگام پردازش رخ داد.")

    finally:
        shutil.rmtree(DOWNLOAD_DIR, ignore_errors=True)
        shutil.rmtree(OUTPUT_DIR, ignore_errors=True)


async def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.AUDIO, process_audio)
    )

    print("ASADI VOCAL REMOVER STARTED")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
