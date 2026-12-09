import os
import re
import random
import logging
from datetime import time
from telegram import Update, ChatPermissions
from telegram.constants import ChatType
from telegram.ext import (
    Application, ContextTypes, MessageHandler, CommandHandler,
    filters, JobQueue
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
log = logging.getLogger("hasan")

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME", "hassanayazbot").lstrip("@").lower()
AUTO_MESSAGES = os.getenv("AUTO_MESSAGES", "true").lower() == "true"

# Hasan's voice: playful, confident, football-club banter.
CALLING_REPLIES = [
    "جانم آقا پسر؟ بگو ببینم چه خبره! 😎",
    "حسن در خدمته؛ فقط حرف حساب بزن 😂",
    "باز منو کار داشتی؟ بفرما!",
    "بگو ببینم، تاکتیکه یا دردسر تازه؟",
    "حاضرَم! کی توی زمین خرابکاری کرده؟ ⚽",
]
GENERAL_REPLIES = [
    "خب خب، ادامه بده ببینم چی می‌گی 😏",
    "این بحث بدون آنالیز من به جایی نمی‌رسه!",
    "آقا پسر، اول توپ رو کنترل کن بعد بحث کن 😂",
    "من فقط می‌گم نظم تیمی یادتون نره!",
    "حرف حساب بود؛ حالا توی زمین هم همین‌قدر خوب باش!",
]
FOOTBALL_REPLIES = [
    "۳، ۶، ۹ یادت نره آقا پسر! ⚽",
    "با پای دور کنترل کن؛ چند بار بگم؟ 😂",
    "اول پاس درست، بعد ادعای بازی‌سازی!",
    "تمرین رو جدی بگیر؛ استعداد بدون نظم فایده نداره.",
]
POOL_REPLIES = [
    "جمعه استخر میای یا باز می‌خوای غیبت بزنی؟ 😂",
    "جمعه وقت ریکاوریه؛ برنامه‌تو هماهنگ کن!",
    "استخر جمعه‌ها سر جاشه؛ جا نمونی آقا پسر!",
]
ANGRY_REPLIES = [
    "آقا پسر، داری شورشو درمیاری! یکم قوانین رو رعایت کن.",
    "آقا پسر، اینجا باشگاهه؛ بی‌نظمی رو بذار کنار.",
    "آقا پسر، این آخرین تذکر دوستانه‌ست. درست رفتار کن.",
    "آقا پسر، با این وضع مجبور می‌شم مدیر گروه رو خبر کنم.",
]
ANALYSIS_REPLIES = [
    "بیا اتاق آنالیز، باید عملکردتو بررسی کنیم. 😎",
    "آنالیز بدون فیلم و تمرین فایده نداره؛ بیا ببینیم چی شده!",
    "اول با پای دور کنترل کن، بعد بیا سراغ آنالیز 😂",
]

def choose(pool):
    return random.choice(pool)

def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())

def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    # Only group administrators may issue moderation commands.
    # This is checked against Telegram's live chat member status.
    return False

async def sender_is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user = update.effective_user
    chat = update.effective_chat
    if not user or not chat:
        return False
    try:
        member = await context.bot.get_chat_member(chat.id, user.id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False

async def bot_is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    chat = update.effective_chat
    if not chat:
        return False
    try:
        member = await context.bot.get_chat_member(chat.id, context.bot.id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False

def target_from_reply_or_mention(update: Update):
    msg = update.effective_message
    if not msg:
        return None
    if msg.reply_to_message and msg.reply_to_message.from_user:
        return msg.reply_to_message.from_user.id
    entities = msg.entities or []
    for ent in entities:
        if ent.type == "text_mention" and ent.user:
            return ent.user.id
    # Username mention cannot reliably resolve to a numeric Telegram ID.
    return None

async def moderation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    chat = update.effective_chat
    if not msg or not chat or chat.type == ChatType.PRIVATE:
        return
    if not await sender_is_admin(update, context):
        await msg.reply_text("آقا پسر، دستور مدیریتی فقط دست ادمین‌های گروهه. 😏")
        return
    if not await bot_is_admin(update, context):
        await msg.reply_text("برای این کار باید منو ادمین کنی و مجوز محدودکردن اعضا رو بدی.")
        return

    text = clean_text(msg.text)
    target_id = target_from_reply_or_mention(update)
    if not target_id:
        await msg.reply_text("آقا پسر، روی پیام طرف ریپلای کن و دستور رو دوباره بگو تا اشتباهی کسی رو هدف نگیرم.")
        return
    if target_id == context.bot.id:
        await msg.reply_text("منو که نمی‌تونی بندازی بیرون آقا پسر! 😂")
        return

    # Confirmation is required before applying a moderation action.
    action = None
    if any(k in text for k in ("بن کن", "مسدود کن", "بنداز بیرون", "اخراج کن")):
        action = "ban"
    elif any(k in text for k in ("ساکتش کن", "سکوتش کن", "ميوت کن", "میوت کن")):
        action = "mute"
    elif any(k in text for k in ("آزادش کن", "رفع سکوت", "ازادش کن")):
        action = "unmute"

    if not action:
        return

    context.chat_data["pending_mod"] = {
        "action": action,
        "target_id": target_id,
        "admin_id": update.effective_user.id,
    }
    names = {"ban": "مسدود کردن", "mute": "ساکت کردن", "unmute": "رفع سکوت"}
    await msg.reply_text(
        f"آقا پسر، مطمئنی می‌خوای این عضو رو {names[action]} کنم؟\n"
        "برای تأیید دستور /confirm و برای لغو /cancel رو بزن."
    )

async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    msg = update.effective_message
    user = update.effective_user
    if not chat or not msg or not user or chat.type == ChatType.PRIVATE:
        return
    pending = context.chat_data.get("pending_mod")
    if not pending or pending.get("admin_id") != user.id:
        await msg.reply_text("دستور مدیریتیِ در انتظار تأیید برای شما پیدا نکردم.")
        return
    if not await sender_is_admin(update, context) or not await bot_is_admin(update, context):
        await msg.reply_text("برای اجرای این دستور، شما و حسن باید دسترسی مدیریتی داشته باشید.")
        return
    target = pending["target_id"]
    try:
        if pending["action"] == "ban":
            await context.bot.ban_chat_member(chat.id, target)
            response = "انجام شد. عضو از گروه مسدود شد."
        elif pending["action"] == "mute":
            await context.bot.restrict_chat_member(
                chat.id, target,
                permissions=ChatPermissions(can_send_messages=False)
            )
            response = "انجام شد. عضو فعلاً سکوت شد."
        else:
            await context.bot.restrict_chat_member(
                chat.id, target,
                permissions=ChatPermissions(
                    can_send_messages=True, can_send_audios=True,
                    can_send_documents=True, can_send_photos=True,
                    can_send_videos=True, can_send_video_notes=True,
                    can_send_voice_notes=True, can_send_polls=True,
                    can_send_other_messages=True, can_add_web_page_previews=True
                )
            )
            response = "محدودیت عضو برداشته شد."
        await msg.reply_text("آقا پسر، " + response)
    except Exception as exc:
        log.exception("Moderation failed: %s", exc)
        await msg.reply_text("نتونستم انجامش بدم؛ مجوزهای ادمین حسن و وضعیت عضو رو بررسی کن.")
    finally:
        context.chat_data.pop("pending_mod", None)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.chat_data.pop("pending_mod", None)
    await update.effective_message.reply_text("باشه آقا پسر، عملیات لغو شد.")

async def handle_group_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    chat = update.effective_chat
    if not msg or not msg.text or not chat or chat.type == ChatType.PRIVATE:
        return
    if msg.from_user and msg.from_user.is_bot:
        return

    text = clean_text(msg.text)
    entities = msg.entities or []
    tagged = any(
        ent.type == "mention" and msg.text[ent.offset:ent.offset + ent.length].lower() == "@" + BOT_USERNAME
        for ent in entities
    )
    replied_to_bot = bool(
        msg.reply_to_message and msg.reply_to_message.from_user
        and msg.reply_to_message.from_user.id == context.bot.id
    )
    called_hasan = bool(re.search(r"(^|[\s،,.!؟])حسن([\s،,.!؟]|$)", text))
    if not (tagged or replied_to_bot or called_hasan):
        return

    # Don't respond to a bare "Hasan" with a moderation action unless the sender is an admin.
    if any(k in text for k in ("بن کن", "مسدود کن", "بنداز بیرون", "اخراج کن",
                               "ساکتش کن", "سکوتش کن", "میوت کن", "ميوت کن",
                               "آزادش کن", "رفع سکوت")):
        await moderation(update, context)
        return

    if any(k in text for k in ("عصبانی", "بی‌نظمی", "بی نظمی", "قانون", "فحش", "دعوا")):
        reply = choose(ANGRY_REPLIES)
    elif any(k in text for k in ("استخر", "جمعه", "ریکاوری")):
        reply = choose(POOL_REPLIES)
    elif any(k in text for k in ("آنالیز", "انالیز", "اتاق")):
        reply = choose(ANALYSIS_REPLIES)
    elif any(k in text for k in ("تمرین", "فوتبال", "تاکتیک", "توپ", "پاس")):
        reply = choose(FOOTBALL_REPLIES)
    elif called_hasan and len(text.split()) <= 2:
        reply = choose(CALLING_REPLIES)
    else:
        reply = choose(GENERAL_REPLIES)
    await msg.reply_text(reply)

async def auto_message(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.chat_id
    await context.bot.send_message(chat_id=chat_id, text=choose([
        "آقا پسرها، از تمرین غافل نشید؛ جمعه منتظر گزارش عملکردتونم! ⚽",
        "کی جمعه استخر میاد؟ غیبت‌ها ثبت می‌شن‌ها 😂",
        "یادتون نره نظم تیمی از خود فوتبال مهم‌تره. حسن حواسش هست 😎",
        "پیا پیویم، یه جلسه آنالیز طلب دارم ازتون!",
        "توپ و تمرین و رفاقت؛ برنامهٔ باشگاه همینه!"
    ]))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "سلام آقا پسر! من حسنِ باشگاه آسمان اندیشه‌ام. توی گروه منو با «حسن» یا @hassanayazbot صدا کن. 😎"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "برای حرف زدن، حسن رو تگ کن، به پیامم ریپلای بزن یا اسمم رو بگو.\n"
        "برای مدیریت: روی پیام عضو ریپلای کن و مثلاً بن کن / ساکتش کن / آزادش کن بنویس؛ "
        "بعد /confirm رو بزن. فقط ادمین‌های گروه می‌تونن."
    )

def main():
    if not TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in your hosting service environment variables.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("confirm", confirm))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_group_message))

    # Frequent but bounded: up to one spontaneous post per group every 6 hours.
    # It starts only after /enable_auto is issued by a group admin.
    async def enable_auto(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.effective_chat.type == ChatType.PRIVATE:
            return
        if not await sender_is_admin(update, context):
            await update.effective_message.reply_text("فقط ادمین گروه می‌تونه پیام‌های خودجوش رو فعال کنه.")
            return
        context.chat_data["auto_enabled"] = True
        await update.effective_message.reply_text("چشم! از این به بعد گاهی سر و کله‌م پیدا می‌شه. 😎")

    async def disable_auto(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.effective_chat.type == ChatType.PRIVATE:
            return
        if not await sender_is_admin(update, context):
            return
        context.chat_data["auto_enabled"] = False
        await update.effective_message.reply_text("باشه، فعلاً ساکت می‌مونم آقا پسر.")

    async def maybe_auto(context: ContextTypes.DEFAULT_TYPE):
        for chat_id, data in list(app.chat_data.items()):
            if data.get("auto_enabled"):
                await auto_message_for_chat(context, chat_id)

    async def auto_message_for_chat(context, chat_id):
        await context.bot.send_message(chat_id=chat_id, text=choose([
            "آقا پسرها، از تمرین غافل نشید؛ جمعه منتظر گزارش عملکردتونم! ⚽",
            "کی جمعه استخر میاد؟ غیبت‌ها ثبت می‌شن‌ها 😂",
            "یادتون نره نظم تیمی از خود فوتبال مهم‌تره. حسن حواسش هست 😎",
            "پیا پیویم، یه جلسه آنالیز طلب دارم ازتون!",
            "توپ و تمرین و رفاقت؛ برنامهٔ باشگاه همینه!"
        ]))

    app.add_handler(CommandHandler("enable_auto", enable_auto))
    app.add_handler(CommandHandler("disable_auto", disable_auto))
    app.job_queue.run_repeating(maybe_auto, interval=6 * 60 * 60, first=6 * 60 * 60)
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
