import os
import re
import random
import logging
from telegram import Update, ChatPermissions
from telegram.constants import ChatType
from telegram.ext import Application, ContextTypes, MessageHandler, CommandHandler, filters

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("hasan")
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME", "hassanayazbot").lstrip("@").lower()

CALLING_REPLIES = [
    "جانم آقا پسر؟ بگو ببینم چه خبره! 😎",
    "حسن در خدمته؛ فقط حرف حساب بزن 😂",
    "باز منو کار داشتی؟ بفرما!",
    "بگو ببینم، تاکتیکه یا دردسر تازه؟",
]
GENERAL_REPLIES = [
    "خب خب، ادامه بده ببینم چی می‌گی 😏",
    "این بحث بدون آنالیز من به جایی نمی‌رسه!",
    "آقا پسر، اول توپ رو کنترل کن بعد بحث کن 😂",
    "نظم تیمی یادتون نره!",
]
ANGRY_REPLIES = [
    "آقا پسر، گوه نخور و درست حرف بزن؛ کل‌کل هم حدی داره!",
    "زر نزن آقا پسر، اول با ادب حرف بزن بعد کری بخون!",
    "آقا پسر، داری زیادی شلوغش می‌کنی؛ جمعش کن!",
    "چرت نگو دیگه؛ اگه حرف حساب داری بزن!",
]
BANTER_REPLIES = [
    "اِ اِ، کری می‌خونی؟ اول بیا تو زمین ببینمت 😂",
    "آقا پسر، زبونت که قویه؛ ببینیم پات هم همین‌طوره؟ 😏",
    "خوبه خوبه، اعتمادبه‌نفستو نگه دار واسه بازی!",
]
APOLOGY_REPLIES = [
    "قبوله آقا پسر، پیش میاد. بریم سراغ فوتبال! 🤝",
    "اشکالی نداره؛ فقط دفعه بعد با ادب‌تر حرف بزن.",
    "قبول، آشتی! حالا تمرین رو جدی بگیر. ⚽",
]
POOL_REPLIES = [
    "جمعه بیا که باید حسابی روت کار کنم! 😎",
    "جمعه استخر و ریکاوری؛ غیبت نداشته باش آقا پسر!",
    "جمعه منتظرتم؛ حوله‌ات یادت نره! 😂",
]
ANALYSIS_REPLIES = [
    "بیا اتاق آنالیز؛ باید عملکردتو بررسی کنیم. 😎",
    "با پای دور کنترل کن، قبل از دریافت توپ سرت رو بالا بیار!",
    "۳، ۶، ۹ رو رعایت کن و بی‌نظمی رو بذار کنار.",
]
TACTIC_REPLIES = [
    "۳-۶-۹ یادت نره آقا پسر! روی جای‌گیری و هماهنگی تیمی کار کن.",
    "۴-۳-۳: سه مهاجم برای فشار از جلو، سه هافبک برای کنترل میانه زمین و چهار مدافع برای حفظ تعادل.",
    "۴-۲-۳-۱: دو هافبک دفاعی تعادل می‌دن و سه بازیکن پشت مهاجم موقعیت‌سازی می‌کنن.",
    "۴-۴-۲: دو خط چهارنفره منظم؛ فاصله خطوط رو کم نگه دارین و با هم حرکت کنین.",
    "۳-۵-۲: سه مدافع، پنج هافبک و دو مهاجم؛ بازیکن‌های کناری باید هم دفاع کنن هم به حمله اضافه بشن.",
]
TRAINING_REPLIES = [
    "تمرین امروز: ۳ ست کنترل و پاس کوتاه با هر دو پا؛ کیفیت پاس از سرعت مهم‌تره.",
    "تمرین: پاس به دیوار، کنترل با پای دور، بعد پاس با پای مخالف؛ هر پا ۲ دقیقه.",
    "تمرین سرعت: چند نوبت شتاب کوتاه با استراحت کافی؛ اول گرم‌کردن پویا یادت نره.",
    "تمرین دریبل: بین چند مانع با هر دو پا حرکت کن و سرت رو تا جای ممکن بالا نگه دار.",
]
FEEDBACK_REPLIES = [
    "با پای دور کنترل کن؛ تک‌روی نکن و قبل از پاس سرت رو بالا بیار.",
    "اول فضای اطرافت رو نگاه کن، بعد توپ رو بگیر؛ تصمیم سریع از دریبل اضافه بهتره.",
    "بدنت رو بین توپ و حریف قرار بده و پاس ساده و دقیق بده.",
    "بعد از پاس ثابت نمون؛ سریع برای گرفتن پاس بعدی حرکت کن.",
]
JOKES = [
    "یه روز دانیال دروازه وایساد، حواسش پرت شد و شلوارش به تیر دروازه گیر کرد؛ همون لحظه گل خورد! 😂",
    "یه روز کیان شوت زد، توپ از فنس رد شد و رفت بیرون؛ خود شوت هم مرخصی گرفت! 😂",
    "یه روز آرمین خواست توپ رو کنج دروازه بزنه، اشتباهی توپ کج رفت و دانیال فقط ماتش برد! 😂",
]
AUTO_MESSAGES = [
    "آقا پسرها، از تمرین غافل نشید؛ جمعه منتظر گزارش عملکردتونم! ⚽",
    "کی جمعه استخر میاد؟ غیبت‌ها ثبت می‌شن‌ها 😂",
    "یادتون نره نظم تیمی از خود فوتبال مهم‌تره. حسن حواسش هست 😎",
    "توپ و تمرین و رفاقت؛ برنامهٔ باشگاه همینه!",
]


def choose(items):
    return random.choice(items)


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


async def sender_is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user, chat = update.effective_user, update.effective_chat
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
    for entity in (msg.entities or []):
        if entity.type == "text_mention" and entity.user:
            return entity.user.id
    return None


async def moderation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg, chat = update.effective_message, update.effective_chat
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
        await msg.reply_text("روی پیام طرف ریپلای کن و دستور رو دوباره بگو تا اشتباهی کسی رو هدف نگیرم.")
        return
    if target_id in (context.bot.id, update.effective_user.id):
        await msg.reply_text("این هدف قابل اجرا نیست آقا پسر! 😂")
        return
    if any(k in text for k in ("ساکتش کن", "سکوتش کن", "میوت کن", "ميوت کن")):
        action = "mute"
    elif any(k in text for k in ("آزادش کن", "رفع سکوت", "ازادش کن")):
        action = "unmute"
    elif any(k in text for k in ("بن کن", "مسدود کن", "بنداز بیرون", "اخراج کن")):
        action = "ban"
    else:
        return
    context.chat_data["pending_mod"] = {
        "action": action,
        "target_id": target_id,
        "admin_id": update.effective_user.id,
    }
    labels = {"mute": "ساکت کردن", "unmute": "رفع سکوت", "ban": "مسدود کردن"}
    await msg.reply_text(
        f"آقا پسر، مطمئنی می‌خوای این عضو رو {labels[action]} کنم؟\n"
        "برای تأیید /confirm و برای لغو /cancel رو بزن."
    )


async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat, msg, user = update.effective_chat, update.effective_message, update.effective_user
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
            response = "انجام شد؛ عضو از گروه مسدود شد."
        elif pending["action"] == "mute":
            await context.bot.restrict_chat_member(
                chat.id, target, permissions=ChatPermissions(can_send_messages=False)
            )
            response = "انجام شد؛ عضو فعلاً سکوت شد."
        else:
            await context.bot.restrict_chat_member(
                chat.id, target,
                permissions=ChatPermissions(
                    can_send_messages=True, can_send_audios=True,
                    can_send_documents=True, can_send_photos=True,
                    can_send_videos=True, can_send_video_notes=True,
                    can_send_voice_notes=True, can_send_polls=True,
                    can_send_other_messages=True, can_add_web_page_previews=True,
                ),
            )
            response = "محدودیت عضو برداشته شد."
        await msg.reply_text("آقا پسر، " + response)
    except Exception:
        log.exception("Moderation failed")
        await msg.reply_text("نتونستم انجامش بدم؛ مجوزهای ادمین حسن و وضعیت عضو رو بررسی کن.")
    finally:
        context.chat_data.pop("pending_mod", None)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.chat_data.pop("pending_mod", None)
    await update.effective_message.reply_text("باشه آقا پسر، عملیات لغو شد.")


async def handle_group_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg, chat = update.effective_message, update.effective_chat
    if not msg or not msg.text or not chat or chat.type == ChatType.PRIVATE:
        return
    if msg.from_user and msg.from_user.is_bot:
        return
    text = clean_text(msg.text)
    entities = msg.entities or []
    tagged = any(
        ent.type == "mention"
        and msg.text[ent.offset:ent.offset + ent.length].lower() == "@" + BOT_USERNAME
        for ent in entities
    )
    replied_to_bot = bool(
        msg.reply_to_message and msg.reply_to_message.from_user
        and msg.reply_to_message.from_user.id == context.bot.id
    )
    called_hasan = bool(re.search(r"(^|[\s،,.!؟])حسن([\s،,.!؟]|$)", text))
    if not (tagged or replied_to_bot or called_hasan):
        return

    moderation_words = ("بن کن", "مسدود کن", "بنداز بیرون", "اخراج کن", "ساکتش کن",
                        "سکوتش کن", "میوت کن", "ميوت کن", "آزادش کن", "رفع سکوت")
    if any(word in text for word in moderation_words):
        await moderation(update, context)
        return

    if any(word in text for word in ("ببخشید", "معذرت", "شرمنده", "اشتباه کردم", "عذرخواهی")):
        reply = choose(APOLOGY_REPLIES)
    elif any(word in text for word in ("کصکش", "کسکش", "گوه", "زر نزن", "چرت نگو", "بی‌شعور", "بی شعور", "خفه شو", "حرومزاده")):
        reply = choose(ANGRY_REPLIES)
    elif any(word in text for word in ("جوک", "لطیفه", "بخندون")):
        reply = choose(JOKES)
    elif any(word in text for word in ("بازخورد", "اشتباه", "چیکار کنم", "چی کار کنم", "نکته فنی")):
        reply = choose(FEEDBACK_REPLIES)
    elif any(word in text for word in ("تمرین", "برنامه تمرینی", "گرم کن", "گرم‌کن")):
        reply = choose(TRAINING_REPLIES)
    elif any(word in text for word in ("تاکتیک", "چیدمان", "سیستم بازی", "۳ ۶ ۹", "3-6-9")):
        reply = choose(TACTIC_REPLIES)
    elif any(word in text for word in ("استخر", "جمعه", "ریکاوری")):
        reply = choose(POOL_REPLIES)
    elif any(word in text for word in ("آنالیز", "انالیز", "اتاق")):
        reply = choose(ANALYSIS_REPLIES)
    elif any(word in text for word in ("کل‌کل", "کل کل", "کری", "شوخی")):
        reply = choose(BANTER_REPLIES)
    elif any(word in text for word in ("فوتبال", "توپ", "پاس", "شوت", "دریبل")):
        reply = choose(FOOTBALL_REPLIES)
    elif called_hasan and len(text.split()) <= 2:
        reply = choose(CALLING_REPLIES)
    else:
        reply = choose(GENERAL_REPLIES)
    await msg.reply_text(reply)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "سلام آقا پسر! من حسنِ باشگاه آسمان اندیشه‌ام. توی گروه منو با «حسن» یا @hassanayazbot صدا کن. 😎"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "برای حرف زدن، حسن رو تگ کن، به پیامم ریپلای بزن یا اسمم رو بگو.\n"
        "برای تاکتیک، تمرین، بازخورد یا جوک هم همین‌طور صدام کن.\n"
        "برای مدیریت، روی پیام عضو ریپلای کن و «حسن ساکتش کن» یا دستور مشابه رو بفرست؛ "
        "بعد /confirm رو بزن. فقط ادمین‌های گروه می‌تونن."
    )


async def enable_auto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == ChatType.PRIVATE:
        return
    if not await sender_is_admin(update, context):
        await update.effective_message.reply_text("فقط ادمین گروه می‌تونه پیام‌های خودجوش رو فعال کنه.")
        return
    context.chat_data["auto_enabled"] = True
    await update.effective_message.reply_text("چشم! از این به بعد گاهی سر و کله‌م پیدا می‌شه. 😎")


async def disable_auto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == ChatType.PRIVATE or not await sender_is_admin(update, context):
        return
    context.chat_data["auto_enabled"] = False
    await update.effective_message.reply_text("باشه، فعلاً ساکت می‌مونم آقا پسر.")


async def maybe_auto(context: ContextTypes.DEFAULT_TYPE):
    for chat_id, data in list(context.application.chat_data.items()):
        if data.get("auto_enabled"):
            try:
                await context.bot.send_message(chat_id=chat_id, text=choose(AUTO_MESSAGES))
            except Exception:
                log.exception("Auto message failed for chat %s", chat_id)


def main():
    if not TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in your environment before starting Hasan.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("confirm", confirm))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("enable_auto", enable_auto))
    app.add_handler(CommandHandler("disable_auto", disable_auto))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_group_message))
    app.job_queue.run_repeating(maybe_auto, interval=6 * 60 * 60, first=6 * 60 * 60)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
