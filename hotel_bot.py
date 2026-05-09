"""
بوت إدارة الفندق
الإصدار: 2.0 - محسن
"""

import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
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

from data.rooms import ROOM_TYPES, HOTEL_INFO, get_room_by_id, calculate_price, EXTRA_SERVICES
from data.booking import (
    create_booking, get_booking, cancel_booking, confirm_booking,
    format_confirmation_message,
    get_bookings_report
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
ADMIN_IDS = []

# ============ حالات المحادثة ============
(
    SELECT_ROOM,
    SELECT_CHECKIN,
    SELECT_CHECKOUT,
    GUEST_INFO,
    EXTRA_SERVICES,
    CONFIRM
) = range(6)

# ============ إنشاء أزرار التواريخ ============
def get_date_buttons(start_date, days=14):
    """إنشاء أزرار للتواريخ (التقويم)"""
    keyboard = []
    row = []

    for i in range(days):
        date = start_date + timedelta(days=i)
        day_name = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"][date.weekday()]
        label = f"{date.day}/{date.month}"
        row.append(InlineKeyboardButton(label, callback_data=f"date_{date.strftime('%Y-%m-%d')}"))

        if len(row) == 4:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    return keyboard

def get_room_buttons():
    """إنشاء أزرار أنواع الغرف - كل غرفة في سطر"""
    keyboard = []

    for room_id, room_data in ROOM_TYPES.items():
        price = room_data["base_price"]
        count = room_data["count"]
        label = f"🏠 {room_data['name']} - {price:,} ج.م ({count} غرف)"
        keyboard.append([InlineKeyboardButton(label, callback_data=f"room_{room_id}")])

    keyboard.append([InlineKeyboardButton("❌ إلغاء", callback_data="cancel")])
    return InlineKeyboardMarkup(keyboard)

def get_services_buttons():
    """أزرار الخدمات الإضافية"""
    keyboard = []

    for service_id, service in EXTRA_SERVICES.items():
        label = f"✅ {service['name']} +{service['price']} ج.م"
        keyboard.append([InlineKeyboardButton(label, callback_data=f"service_{service_id}")])

    keyboard.append([InlineKeyboardButton("➡️ التالي", callback_data="next")])
    return InlineKeyboardMarkup(keyboard)

# ============ أوامر البوت ============
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أمر البداية /start"""
    welcome = f"""🏨 *مرحباً بك في {HOTEL_INFO['name']}!*

━━━━━━━━━━━━━━━━━━━━━━

🛏️ *للحجز:* اضغط على /book

🔍 *لمعرفة الغرف:* اضغط على /rooms

ℹ️ *معلومات الفندق:* اضغط على /info

━━━━━━━━━━━━━━━━━━━━━━

📞 للتواصل:
📱 {HOTEL_INFO['phone']}
💬 واتساب: wa.me/{HOTEL_INFO['whatsapp']}
"""
    await update.message.reply_text(welcome, parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أمر المساعدة"""
    help_text = """📖 *الأوامر:*

🛏️ /book - حجز جديد
🔍 /rooms - أنواع الغرف
ℹ️ /info - معلومات الفندق
🍳 /breakfast - الإفطار
🏨 /arrival - الوصول
"""
    await update.message.reply_text(help_text, parse_mode="Markdown")

async def rooms_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """عرض أنواع الغرف"""
    rooms_list = "*🛏️ الغرف المتاحة:*\n\n"

    for room_id, room_data in ROOM_TYPES.items():
        rooms_list += f"""🏠 *{room_data['name']}*
📐 {room_data['size']} | 🛏️ {room_data['bed_type']}
👥 حتى {room_data['max_guests']} أشخاص
💰 {room_data['base_price']:,} ج.م/الليلة
📦 المتاح: {room_data['count']} غرف

"""

    keyboard = [[InlineKeyboardButton("🛏️ احجز الآن", callback_data="start_booking")]]
    await update.message.reply_text(rooms_list, parse_mode="Markdown",
                                   reply_markup=InlineKeyboardMarkup(keyboard))

async def book_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بدء عملية الحجز"""
    context.user_data.clear()

    text = "*🛏️ اختر نوع الغرفة:*\n\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n"
    for room_id, room_data in ROOM_TYPES.items():
        text += f"🏠 {room_data['name']}\n"
        text += f"   💰 {room_data['base_price']:,} ج.م | 📦 {room_data['count']} غرف\n\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n"
    text += "اضغط على نوع الغرفة للبدء 👇"

    await update.message.reply_text(text, parse_mode="Markdown",
                                   reply_markup=get_room_buttons())
    return SELECT_ROOM

async def info_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معلومات الفندق"""
    info_text = f"""🏨 *{HOTEL_INFO['name']}*

📍 {HOTEL_INFO['address']}

📞 {HOTEL_INFO['phone']}
💬 wa.me/{HOTEL_INFO['whatsapp']}

⏰ الاستقبال: 24 ساعة
🅿️ موقف + واي فاي مجاني
"""
    await update.message.reply_text(info_text, parse_mode="Markdown")

async def breakfast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """خدمة الإفطار"""
    await update.message.reply_text(
        "🍳 *خدمة الإفطار*\n\n⏰ 7:00 - 10:00 صباحاً\n📍 المطعم (الطابق الأرضي)\n\n🆓 مشمول:\n• Buffet مفتوح\n• مشروبات ساخنة وباردة\n• فواكه طازجة",
        parse_mode="Markdown"
    )

async def arrival_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معلومات الوصول"""
    await update.message.reply_text(
        f"""🏨 *معلومات الوصول*

📍 {HOTEL_INFO['address']}

🔑 عند الوصول:
1️⃣ توجه للاستقبال
2️⃣ اعرض رقم الحجز
3️⃣ استلم المفتاح

🕐 الوصول: 2:00 ظهراً
🕐 المغادرة: 12:00 ظهراً

💳 الدفع: نقداً أو بطاقة
""",
        parse_mode="Markdown"
    )

# ============ معالج الحجز ============
async def select_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اختيار نوع الغرفة"""
    query = update.callback_query
    await query.answer()  # تأكيد الضغط على الزر

    if query.data == "cancel":
        await query.edit_message_text("❌ تم إلغاء الحجز")
        return ConversationHandler.END

    if query.data == "start_booking":
        text = "*🛏️ اختر نوع الغرفة:*\n\n"
        for room_id, room_data in ROOM_TYPES.items():
            text += f"🏠 {room_data['name']}\n"
            text += f"   💰 {room_data['base_price']:,} ج.م | 📦 {room_data['count']} غرف\n\n"
        await query.edit_message_text(text, parse_mode="Markdown",
                                     reply_markup=get_room_buttons())
        return SELECT_ROOM

    if query.data.startswith("room_"):
        room_id = query.data.replace("room_", "")
        room = get_room_by_id(room_id)

        if room:
            context.user_data["room_type"] = room_id
            context.user_data["room_name"] = room["name"]
            context.user_data["room_price"] = room["base_price"]

            # عرض تفاصيل + اختيار التاريخ
            today = datetime.now()
            text = f"""🏨 *{room['name']}*

📐 المساحة: {room['size']}
🛏️ السرير: {room['bed_type']}
👥 حتى {room['max_guests']} أشخاص
💰 {room['base_price']:,} ج.م / الليلة

━━━━━━━━━━━━━━━━━━━━━━

📅 *اختر تاريخ الوصول:*
اضغط على التاريخ 👇
"""

            keyboard = get_date_buttons(today, 14)
            keyboard.append([InlineKeyboardButton("➡️ التالي", callback_data="next_dates")])

            await query.edit_message_text(text, parse_mode="Markdown",
                                         reply_markup=InlineKeyboardMarkup(keyboard))
            return SELECT_CHECKIN

    return SELECT_ROOM

async def select_checkin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اختيار تاريخ الوصول"""
    query = update.callback_query
    await query.answer()

    if query.data == "next_dates" or query.data == "next":
        # عرض اختيار تاريخ الوصول
        today = datetime.now()
        text = "*📅 اختر تاريخ الوصول:*\n\n"

        keyboard = get_date_buttons(today, 14)
        keyboard.append([InlineKeyboardButton("➡️ التالي", callback_data="next_dates")])

        await query.edit_message_text(text, parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECT_CHECKIN

    if query.data.startswith("date_"):
        checkin_date = query.data.replace("date_", "")
        context.user_data["checkin_date"] = checkin_date

        # عرض اختيار تاريخ المغادرة
        checkin = datetime.strptime(checkin_date, "%Y-%m-%d")
        text = "*📅 اختر تاريخ المغادرة:*\n\n"

        keyboard = get_date_buttons(checkin + timedelta(days=1), 14)
        keyboard.append([InlineKeyboardButton("↩️ تغيير الوصول", callback_data="change_checkin")])

        await query.edit_message_text(text, parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECT_CHECKOUT

    if query.data == "change_checkin":
        today = datetime.now()
        text = "*📅 اختر تاريخ الوصول:*\n\n"

        keyboard = get_date_buttons(today, 14)

        await query.edit_message_text(text, parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECT_CHECKIN

    return SELECT_CHECKIN

async def select_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اختيار تاريخ المغادرة"""
    query = update.callback_query
    await query.answer()

    if query.data.startswith("date_"):
        checkout_date = query.data.replace("date_", "")
        context.user_data["checkout_date"] = checkout_date

        # حساب عدد الليالي والسعر
        checkin = datetime.strptime(context.user_data["checkin_date"], "%Y-%m-%d")
        checkout = datetime.strptime(checkout_date, "%Y-%m-%d")
        nights = (checkout - checkin).days
        price_per_night = context.user_data["room_price"]
        total_price = price_per_night * nights

        context.user_data["nights"] = nights
        context.user_data["total_price"] = total_price

        # عرض معلومات النزيل
        text = f"""✅ *تم تحديد التواريخ!*

📅 الوصول: {checkin.strftime('%d/%m/%Y')}
📅 المغادرة: {checkout.strftime('%d/%m/%Y')}
🌙 المدة: {nights} ليالي

━━━━━━━━━━━━━━━━━━━━━━

💰 *السعر الإجمالي:*
   {nights} × {price_per_night:,} = *{total_price:,} ج.م*

━━━━━━━━━━━━━━━━━━━━━━

👤 *أدخل بيانات النزيل:*

📝 الاسم الكامل:"""

        await query.edit_message_text(text, parse_mode="Markdown")
        return GUEST_INFO

    if query.data == "change_checkin":
        today = datetime.now()
        text = "*📅 اختر تاريخ الوصول:*\n\n"

        keyboard = get_date_buttons(today, 14)

        await query.edit_message_text(text, parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECT_CHECKIN

    return SELECT_CHECKOUT

async def guest_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """طلب معلومات النزيل"""
    if "guest_name" not in context.user_data:
        context.user_data["guest_name"] = update.message.text
        await update.message.reply_text("📱 رقم الهاتف:")
        return GUEST_INFO

    if "guest_phone" not in context.user_data:
        context.user_data["guest_phone"] = update.message.text
        await update.message.reply_text("📧 البريد الإلكتروني (اختياري):")
        return GUEST_INFO

    # تم جمع كل المعلومات
    context.user_data["guest_email"] = update.message.text or "غير محدد"

    # عرض ملخص الحجز
    room = get_room_by_id(context.user_data["room_type"])
    checkin = datetime.strptime(context.user_data["checkin_date"], "%Y-%m-%d")
    checkout = datetime.strptime(context.user_data["checkout_date"], "%Y-%m-%d")

    text = f"""📋 *ملخص الحجز*

━━━━━━━━━━━━━━━━━━━━━━

🏨 الغرفة: {context.user_data['room_name']}
📅 الوصول: {checkin.strftime('%d/%m/%Y')}
📅 المغادرة: {checkout.strftime('%d/%m/%Y')}
🌙 المدة: {context.user_data['nights']} ليالي

👤 النزيل: {context.user_data['guest_name']}
📱 الهاتف: {context.user_data['guest_phone']}
📧 البريد: {context.user_data['guest_email']}

━━━━━━━━━━━━━━━━━━━━━━

💰 *السعر الإجمالي: {context.user_data['total_price']:,} ج.م*

━━━━━━━━━━━━━━━━━━━━━━

✨ *خدمات إضافية (اختياري):*
"""

    await update.message.reply_text(text, parse_mode="Markdown",
                                   reply_markup=get_services_buttons())
    return EXTRA_SERVICES

async def extra_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اختيار خدمات إضافية"""
    query = update.callback_query
    await query.answer()

    if query.data == "next":
        # عرض صفحة التأكيد
        return await show_confirmation(update, context)

    if query.data.startswith("service_"):
        service_id = query.data.replace("service_", "")

        if "services" not in context.user_data:
            context.user_data["services"] = []

        if service_id in context.user_data["services"]:
            context.user_data["services"].remove(service_id)
        else:
            context.user_data["services"].append(service_id)

        # حساب السعر الجديد
        services_total = sum(EXTRA_SERVICES.get(s, {}).get("price", 0)
                           for s in context.user_data.get("services", []))
        total = context.user_data["total_price"] + services_total

        text = f"✅ *الخدمات المختارة:*\n\n"
        for sid in context.user_data.get("services", []):
            svc = EXTRA_SERVICES.get(sid)
            if svc:
                text += f"• {svc['name']}: {svc['price']} ج.م\n"

        text += f"\n💰 السعر الكلي: *{total:,} ج.م*"

        keyboard = [[InlineKeyboardButton("➡️ التالي", callback_data="next")]]
        await query.edit_message_text(text, parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup(keyboard))
        return EXTRA_SERVICES

    return EXTRA_SERVICES

async def show_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """عرض صفحة التأكيد"""
    query = update.callback_query

    room = get_room_by_id(context.user_data["room_type"])
    checkin = datetime.strptime(context.user_data["checkin_date"], "%Y-%m-%d")
    checkout = datetime.strptime(context.user_data["checkout_date"], "%Y-%m-%d")

    services_total = sum(EXTRA_SERVICES.get(s, {}).get("price", 0)
                       for s in context.user_data.get("services", []))
    total = context.user_data["total_price"] + services_total

    text = f"""📋 *تأكيد الحجز*

━━━━━━━━━━━━━━━━━━━━━━

🏨 الغرفة: {context.user_data['room_name']}
📅 الوصول: {checkin.strftime('%d/%m/%Y')}
📅 المغادرة: {checkout.strftime('%d/%m/%Y')}
🌙 المدة: {context.user_data['nights']} ليالي

👤 النزيل: {context.user_data['guest_name']}
📱 الهاتف: {context.user_data['guest_phone']}

━━━━━━━━━━━━━━━━━━━━━━

💰 *تفاصيل السعر:*
   الغرفة ({context.user_data['nights']} ليالي): {context.user_data['total_price']:,} ج.م"""

    if context.user_data.get("services"):
        text += "\n   📌 الخدمات:"
        for sid in context.user_data["services"]:
            svc = EXTRA_SERVICES.get(sid)
            if svc:
                text += f"\n   • {svc['name']}: {svc['price']} ج.م"

    text += f"""

━━━━━━━━━━━━━━━━━━━━━━

💵 *الإجمالي: {total:,} ج.م*

━━━━━━━━━━━━━━━━━━━━━━

✅ اضغط 'تأكيد الحجز' لإتمام العملية
"""

    keyboard = [
        [InlineKeyboardButton("✅ تأكيد الحجز", callback_data="final_confirm")],
        [InlineKeyboardButton("❌ إلغاء", callback_data="cancel")]
    ]

    if query:
        await query.edit_message_text(text, parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, parse_mode="Markdown",
                                       reply_markup=InlineKeyboardMarkup(keyboard))

    return CONFIRM

async def confirm_booking(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تأكيد الحجز النهائي"""
    query = update.callback_query
    await query.answer()

    if query.data == "cancel":
        await query.edit_message_text("❌ تم إلغاء الحجز")
        return ConversationHandler.END

    if query.data == "final_confirm":
        # إنشاء الحجز
        booking = create_booking(
            room_type=context.user_data["room_type"],
            guest_name=context.user_data["guest_name"],
            guest_phone=context.user_data["guest_phone"],
            guest_email=context.user_data["guest_email"],
            checkin_date=context.user_data["checkin_date"],
            checkout_date=context.user_data["checkout_date"],
            guests_count=1,
            extra_services=context.user_data.get("services", [])
        )

        if booking:
            confirmation = format_confirmation_message(booking)
            await query.edit_message_text(confirmation, parse_mode="Markdown")
        else:
            await query.edit_message_text("⚠️ حدث خطأ! حاول مرة أخرى")

        return ConversationHandler.END

    return CONFIRM

# ============ تقرير الحجوزات ============
async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تقرير الحجوزات"""
    user_id = update.effective_user.id

    if ADMIN_IDS and user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ عذراً! هذا الأمر للمالك فقط.")
        return

    report = get_bookings_report()
    await update.message.reply_text(report, parse_mode="Markdown")

# ============ تشغيل البوت ============
def main():
    """الدالة الرئيسية"""
    print("="*50)
    print("🏨 بوت إدارة الفندق v2.0")
    print("="*50)

    app = Application.builder().token(BOT_TOKEN).build()

    # معالج الحجز
    book_conv = ConversationHandler(
        entry_points=[CommandHandler("book", book_command)],
        states={
            SELECT_ROOM: [CallbackQueryHandler(select_room)],
            SELECT_CHECKIN: [CallbackQueryHandler(select_checkin)],
            SELECT_CHECKOUT: [CallbackQueryHandler(select_checkout)],
            GUEST_INFO: [MessageHandler(filters.TEXT & ~filters.COMMAND, guest_info)],
            EXTRA_SERVICES: [CallbackQueryHandler(extra_services)],
            CONFIRM: [CallbackQueryHandler(confirm_booking)],
        },
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)],
    )

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("rooms", rooms_command))
    app.add_handler(CommandHandler("info", info_command))
    app.add_handler(CommandHandler("breakfast", breakfast_command))
    app.add_handler(CommandHandler("arrival", arrival_command))
    app.add_handler(CommandHandler("report", report_command))
    app.add_handler(book_conv)

    print("✅ البوت يعمل الآن!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()