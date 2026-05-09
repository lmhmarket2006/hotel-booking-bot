"""
بوت إدارة الفندق
الإصدار: 1.0
"""

import logging
import asyncio
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.rooms import ROOM_TYPES, HOTEL_INFO, get_available_rooms, get_room_by_id, calculate_price, format_room_info, EXTRA_SERVICES
from data.booking import (
    create_booking, get_booking, cancel_booking, confirm_booking,
    format_confirmation_message, format_booking_form,
    format_breakfast_message, format_arrival_message,
    get_bookings_report, BOOKING_STATUS
)

# ============ إعداد التسجيل ============
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============ إعدادات البوت ============
BOT_TOKEN = "8153121205:AAFx5a-ISgTcjfQSRa2fsnmBqNWIvir6r_c"

# ============ أرقام المستخدمين المسموح لهم (للمدير فقط) ============
# أضف رقمك هنا - ابحث عن رقمك من @userinfobot
ADMIN_IDS = [
    123456789,  # غيّر هذا برقمك
]

# ============ حالات المحادثة ============
(
    SELECT_ROOM,
    GUEST_NAME,
    GUEST_PHONE,
    GUEST_EMAIL,
    CHECKIN_DATE,
    CHECKOUT_DATE,
    GUESTS_COUNT,
    EXTRA_SERVICES_SELECT,
    CONFIRM_BOOKING
) = range(9)

# ============ أزرار أنواع الغرف ============
def get_room_buttons():
    """إنشاء أزرار أنواع الغرف"""
    keyboard = []
    row = []

    for i, (room_id, room_data) in enumerate(ROOM_TYPES.items()):
        count = room_data["count"]
        price = room_data["base_price"]
        label = f"{room_data['name']}\n💰 {price:,} ج.م | {count} غرف"
        row.append(InlineKeyboardButton(label, callback_data=f"room_{room_id}"))

        if len(row) == 2:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton("❌ إلغاء", callback_data="cancel")])
    return InlineKeyboardMarkup(keyboard)

# ============ أوامر البوت ============
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أمر البداية /start"""
    welcome = f"""
🏨 *مرحباً بك في {HOTEL_INFO['name']}!*

يسعدنا خدمتك! كيف يمكنني مساعدتك؟

━━━━━━━━━━━━━━━━━━━━━━

🛏️ *للحجز:*
   اضغط على /book للبدء

🔍 *لمعرفة الغرف:*
   اضغط على /rooms

📋 *لمتابعة حجزك:*
   اضغط على /mybooking

📊 *تقارير (للإدارة):*
   اضغط على /report

ℹ️ *معلومات الفندق:*
   اضغط على /info

━━━━━━━━━━━━━━━━━━━━━━

📞 للتواصل المباشر:
   📱 {HOTEL_INFO['phone']}
   💬 واتساب: {HOTEL_INFO['whatsapp']}
"""

    await update.message.reply_text(welcome, parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أمر المساعدة"""
    help_text = """
📖 *الأوامر المتاحة:*

🛏️ /book - حجز غرفة جديدة
🔍 /rooms - عرض أنواع الغرف
📋 /mybooking - متابعة الحجز
📊 /report - تقارير الحجوزات
ℹ️ /info - معلومات الفندق
🍳 /breakfast - خدمة الإفطار
🏨 /arrival - معلومات الوصول

❓ للمزيد من المساعدة تواصل معنا
"""
    await update.message.reply_text(help_text, parse_mode="Markdown")

async def rooms_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """عرض أنواع الغرف"""
    rooms_list = "*🛏️ أنواع الغرف المتاحة:*\n\n"

    for room_id, room_data in ROOM_TYPES.items():
        rooms_list += f"""
🏠 *{room_data['name']}*
   📐 المساحة: {room_data['size']}
   🛏️ السرير: {room_data['bed_type']}
   👥 حتى: {room_data['max_guests']} أشخاص
   💰 {room_data['base_price']:,} ج.م / الليلة
   📦 المتاح: {room_data['count']} غرف

"""

    keyboard = [
        [InlineKeyboardButton("🛏️ احجز الآن", callback_data="start_booking")],
        [InlineKeyboardButton("📋 تفاصيل أكثر", callback_data="show_details")]
    ]
    await update.message.reply_text(rooms_list, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def book_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بدء عملية الحجز"""
    await update.message.reply_text(
        "🛏️ *اختر نوع الغرفة:*\n\nاضغط على نوع الغرفة للبدء",
        parse_mode="Markdown",
        reply_markup=get_room_buttons()
    )
    return SELECT_ROOM

async def info_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معلومات الفندق"""
    info_text = f"""
🏨 *{HOTEL_INFO['name']}*

📍 *العنوان:*
{HOTEL_INFO['address']}

📞 *التواصل:*
   هاتف: {HOTEL_INFO['phone']}
   واتساب: {HOTEL_INFO['whatsapp']}
   بريد: {HOTEL_INFO['email']}

⏰ *أوقات العمل:*
   🏢 الاستقبال: 24 ساعة
   🍳 المطعم: 7 صباحاً - 11 مساءً
   🧹 housekeeping: 8 صباحاً - 8 مساءً

🅿️ *المرافق:*
   ✅ موقف سيارات مجاني
   ✅ واي فاي مجاني
   ✅ مطعم
   ✅ خدمة غرف
   ✅ صراف آلي
"""
    await update.message.reply_text(info_text, parse_mode="Markdown")

async def breakfast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """خدمة الإفطار"""
    await update.message.reply_text(
        format_breakfast_message(),
        parse_mode="Markdown"
    )

async def arrival_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معلومات الوصول"""
    await update.message.reply_text(
        format_arrival_message(),
        parse_mode="Markdown"
    )

# ============ معالج الحجز (ConversationHandler) ============
async def select_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اختيار نوع الغرفة"""
    query = update.callback_query

    if query.data == "cancel":
        await query.edit_message_text("❌ تم إلغاء العملية")
        return ConversationHandler.END

    if query.data == "start_booking":
        await query.edit_message_text(
            "🛏️ *اختر نوع الغرفة:*\n\nاضغط على نوع الغرفة للبدء",
            parse_mode="Markdown",
            reply_markup=get_room_buttons()
        )
        return SELECT_ROOM

    if query.data.startswith("room_"):
        room_id = query.data.replace("room_", "")
        room = get_room_by_id(room_id)

        if room:
            context.user_data["room_type"] = room_id
            context.user_data["room_name"] = room["name"]

            # عرض تفاصيل الغرفة
            details = format_room_info(room_id)

            # طلب اسم النزيل
            details += "\n\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
            details += "📝 *أدخل اسم النزيل الكامل:*"

            await query.edit_message_text(details, parse_mode="Markdown")
            return GUEST_NAME

    await query.edit_message_text("⚠️ حدث خطأ، حاول مرة أخرى")
    return ConversationHandler.END

async def guest_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """طلب اسم النزيل"""
    context.user_data["guest_name"] = update.message.text

    await update.message.reply_text(
        "📱 *أدخل رقم الهاتف:*\n\n(للتواصل معك)",
        parse_mode="Markdown"
    )
    return GUEST_PHONE

async def guest_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """طلب رقم الهاتف"""
    context.user_data["guest_phone"] = update.message.text

    await update.message.reply_text(
        "📧 *أدخل البريد الإلكتروني:*\n\n(اختياري - للبيانات)",
        parse_mode="Markdown"
    )
    return GUEST_EMAIL

async def guest_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """طلب البريد الإلكتروني"""
    context.user_data["guest_email"] = update.message.text if update.message.text else "غير محدد"

    today = datetime.now().strftime("%Y-%m-%d")
    next_month = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    await update.message.reply_text(
        f"📅 *تاريخ الوصول:*\n\nأدخل التاريخ بصيغة YYYY-MM-DD\nمثال: {today}\n(أو اليوم نفسه للحجز الفوري)",
        parse_mode="Markdown"
    )
    return CHECKIN_DATE

async def checkin_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """طلب تاريخ الوصول"""
    try:
        checkin = datetime.strptime(update.message.text, "%Y-%m-%d")
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        if checkin < today:
            await update.message.reply_text("⚠️ لا يمكن الحجز في تاريخ ماضٍ!\nأدخل تاريخاً صحيحاً:")
            return CHECKIN_DATE

        context.user_data["checkin_date"] = update.message.text

        await update.message.reply_text(
            "📅 *تاريخ المغادرة:*\n\nأدخل التاريخ بصيغة YYYY-MM-DD\nمثال: 2026-05-15",
            parse_mode="Markdown"
        )
        return CHECKOUT_DATE

    except ValueError:
        await update.message.reply_text("⚠️ الصيغة غير صحيحة!\nأدخل التاريخ بصيغة YYYY-MM-DD")
        return CHECKOUT_DATE

async def checkout_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """طلب تاريخ المغادرة"""
    try:
        checkout = datetime.strptime(update.message.text, "%Y-%m-%d")
        checkin = datetime.strptime(context.user_data["checkin_date"], "%Y-%m-%d")

        if checkout <= checkin:
            await update.message.reply_text("⚠️ تاريخ المغادرة يجب أن يكون بعد الوصول!\nأدخل تاريخاً صحيحاً:")
            return CHECKOUT_DATE

        context.user_data["checkout_date"] = update.message.text
        nights = (checkout - checkin).days
        context.user_data["nights"] = nights

        room_id = context.user_data["room_type"]
        room = get_room_by_id(room_id)
        total_price = calculate_price(room_id, nights)

        await update.message.reply_text(
            f"👥 *عدد الضيوف:*\n\nالحد الأقصى: {room['max_guests']} أشخاص\n\nأدخل عدد الضيوف (أرقام فقط):",
            parse_mode="Markdown"
        )
        return GUESTS_COUNT

    except ValueError:
        await update.message.reply_text("⚠️ الصيغة غير صحيحة!\nأدخل التاريخ بصيغة YYYY-MM-DD")
        return CHECKOUT_DATE

async def guests_count(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """طلب عدد الضيوف"""
    try:
        guests = int(update.message.text)
        room_id = context.user_data["room_type"]
        room = get_room_by_id(room_id)

        if guests > room["max_guests"]:
            await update.message.reply_text(f"⚠️ الحد الأقصى {room['max_guests']} أشخاص!\nأدخل عدداً صحيحاً:")
            return GUESTS_COUNT

        context.user_data["guests_count"] = guests

        # عرض ملخص الحجز + اختيار الخدمات الإضافية
        nights = context.user_data["nights"]
        total_price = calculate_price(room_id, nights)

        summary = f"""
📋 *ملخص الحجز:*

🛏️ الغرفة: {context.user_data['room_name']}
📅 الوصول: {context.user_data['checkin_date']}
📅 المغادرة: {context.user_data['checkout_date']}
🌙 المدة: {nights} ليالي
👥 الضيوف: {guests} أشخاص

💰 السعر: {total_price:,} ج.م

━━━━━━━━━━━━━━━━━━━━━━

✨ *خدمات إضافية (اختياري):*

"""

        # أزرار الخدمات الإضافية
        keyboard = []
        row = []
        for i, (service_id, service) in enumerate(EXTRA_SERVICES.items()):
            label = f"{service['name']} +{service['price']} ج.م"
            row.append(InlineKeyboardButton(label, callback_data=f"extra_{service_id}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []

        if row:
            keyboard.append(row)

        keyboard.append([InlineKeyboardButton("➡️ التالي", callback_data="next_services")])
        keyboard.append([InlineKeyboardButton("📋 تأكيد الحجز", callback_data="confirm")])

        await update.message.reply_text(summary, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

        context.user_data["extra_services"] = []
        return EXTRA_SERVICES_SELECT

    except ValueError:
        await update.message.reply_text("⚠️ أدخل رقماً فقط!")
        return GUESTS_COUNT

async def extra_services_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اختيار خدمات إضافية"""
    query = update.callback_query

    if query.data.startswith("extra_"):
        service_id = query.data.replace("extra_", "")
        if service_id not in context.user_data["extra_services"]:
            context.user_data["extra_services"].append(service_id)

        from data.rooms import EXTRA_SERVICES
        services_text = "✅ الخدمات المختارة:\n"
        total = 0
        for sid in context.user_data["extra_services"]:
            svc = EXTRA_SERVICES.get(sid)
            if svc:
                services_text += f"   • {svc['name']}: {svc['price']} ج.م\n"
                total += svc["price"]

        # حساب السعر الكلي
        nights = context.user_data["nights"]
        room_id = context.user_data["room_type"]
        room = get_room_by_id(room_id)
        base_total = room["base_price"] * nights

        services_text += f"\n💰 الإجمالي: {base_total + total:,} ج.م"

        await query.edit_message_text(
            services_text + "\n\nاضغط 'التالي' للمتابعة",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➡️ التالي", callback_data="next_services")]
            ])
        )
        return EXTRA_SERVICES_SELECT

    if query.data == "next_services" or query.data == "confirm":
        # إنشاء الحجز
        nights = context.user_data["nights"]
        room_id = context.user_data["room_type"]

        from data.rooms import EXTRA_SERVICES
        services_price = sum(EXTRA_SERVICES.get(s, {}).get("price", 0) for s in context.user_data.get("extra_services", []))

        base_price = get_room_by_id(room_id)["base_price"] * nights
        total_price = base_price + services_price

        booking = create_booking(
            room_type=room_id,
            guest_name=context.user_data["guest_name"],
            guest_phone=context.user_data["guest_phone"],
            guest_email=context.user_data["guest_email"],
            checkin_date=context.user_data["checkin_date"],
            checkout_date=context.user_data["checkout_date"],
            guests_count=context.user_data["guests_count"],
            extra_services=context.user_data.get("extra_services", [])
        )

        # عرض تأكيد الحجز
        confirmation = format_confirmation_message(booking)
        await query.edit_message_text(confirmation, parse_mode="Markdown")

        return ConversationHandler.END

    await query.edit_message_text("⚠️ حدث خطأ")
    return ConversationHandler.END

# ============ تأكيد الحجز ============
async def confirm_booking_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تأكيد حجز"""
    if not context.args:
        await update.message.reply_text("📋 *أدخل رقم الحجز:*\n\n/mycancel [رقم الحجز]")
        return

    booking_id = context.args[0]
    booking = get_booking(booking_id)

    if booking:
        confirm_booking(booking_id)
        await update.message.reply_text(
            f"✅ *تم تأكيد الحجز!* `{booking_id}`",
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text("⚠️ الحجز غير موجود!")

# ============ إلغاء الحجز ============
async def cancel_booking_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إلغاء حجز"""
    if not context.args:
        await update.message.reply_text("📋 *أدخل رقم الحجز:*\n\n/mycancel [رقم الحجز]")
        return

    booking_id = context.args[0]
    booking = get_booking(booking_id)

    if booking:
        cancel_booking(booking_id)
        await update.message.reply_text(
            f"❌ *تم إلغاء الحجز!* `{booking_id}`",
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text("⚠️ الحجز غير موجود!")

# ============ تقرير الحجوزات ============
async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تقرير الحجوزات (للمدير فقط)"""
    user_id = update.effective_user.id

    # التحقق من صلاحية المدير
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ عذراً! هذا الأمر للمالك فقط.")
        return

    report = get_bookings_report()
    await update.message.reply_text(report, parse_mode="Markdown")

# ============ تشغيل البوت ============
def main():
    """الدالة الرئيسية"""

    print("="*50)
    print("🏨 بوت إدارة الفندق")
    print("="*50)

    app = Application.builder().token(BOT_TOKEN).build()

    # معالج الحجز
    book_conv = ConversationHandler(
        entry_points=[CommandHandler("book", book_command)],
        states={
            SELECT_ROOM: [CallbackQueryHandler(select_room)],
            GUEST_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, guest_name)],
            GUEST_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, guest_phone)],
            GUEST_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, guest_email)],
            CHECKIN_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, checkin_date)],
            CHECKOUT_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, checkout_date)],
            GUESTS_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, guests_count)],
            EXTRA_SERVICES_SELECT: [CallbackQueryHandler(extra_services_select)],
        },
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)],
    )

    # إضافة الأوامر
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("rooms", rooms_command))
    app.add_handler(CommandHandler("info", info_command))
    app.add_handler(CommandHandler("breakfast", breakfast_command))
    app.add_handler(CommandHandler("arrival", arrival_command))
    app.add_handler(CommandHandler("confirm", confirm_booking_command))
    app.add_handler(CommandHandler("cancel", cancel_booking_command))
    app.add_handler(CommandHandler("report", report_command))

    # معالج الحجز
    app.add_handler(book_conv)

    print("✅ البوت يعمل الآن!")
    print("📱 افتح تليجرام وتفاعل مع البوت")
    print("🛑 اضغط Ctrl+C لإيقاف البوت")
    print("="*50)

    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()