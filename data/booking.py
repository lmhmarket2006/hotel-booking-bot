"""
نظام حجز الفندق
"""

import json
import uuid
from datetime import datetime, timedelta
from data.rooms import ROOM_TYPES, HOTEL_INFO, calculate_price, get_room_by_id

# ============ قاعدة بيانات الحجوزات (في الذاكرة) ============
# في الإنتاج، استخدم قاعدة بيانات حقيقية مثل SQLite أو PostgreSQL
bookings_db = {}  # {booking_id: booking_data}

# ============ حالة الحجز ============
BOOKING_STATUS = {
    "PENDING": "في انتظار التأكيد",
    "CONFIRMED": "مؤكد",
    "CANCELLED": "ملغي",
    "COMPLETED": "مكتمل",
    "NO_SHOW": "لم يظهر"
}

# ============ إنشاء حجز جديد ============
def create_booking(
    room_type,
    guest_name,
    guest_phone,
    guest_email,
    checkin_date,
    checkout_date,
    guests_count,
    special_requests="",
    extra_services=None
):
    """إنشاء حجز جديد"""

    booking_id = str(uuid.uuid4())[:8].upper()
    checkin = datetime.strptime(checkin_date, "%Y-%m-%d")
    checkout = datetime.strptime(checkout_date, "%Y-%m-%d")
    nights = (checkout - checkin).days

    room = get_room_by_id(room_type)
    if not room:
        return None

    # حساب السعر
    base_price = room["base_price"] * nights

    services_price = 0
    if extra_services:
        from data.rooms import EXTRA_SERVICES
        for service in extra_services:
            if service in EXTRA_SERVICES:
                services_price += EXTRA_SERVICES[service]["price"]

    total_price = base_price + services_price

    # إنشاء سجل الحجز
    booking = {
        "booking_id": booking_id,
        "room_type": room_type,
        "room_name": room["name"],
        "room_id": room_type,
        "guest_name": guest_name,
        "guest_phone": guest_phone,
        "guest_email": guest_email,
        "checkin_date": checkin_date,
        "checkout_date": checkout_date,
        "checkin_time": "14:00",  # وقت الوصول الرسمي
        "checkout_time": "12:00",  # وقت المغادرة الرسمي
        "nights": nights,
        "guests_count": guests_count,
        "base_price": base_price,
        "services_price": services_price,
        "total_price": total_price,
        "extra_services": extra_services or [],
        "special_requests": special_requests,
        "status": BOOKING_STATUS["PENDING"],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "confirmation_code": f"HTL-{booking_id}"
    }

    # حفظ في قاعدة البيانات
    bookings_db[booking_id] = booking

    return booking

# ============ تنسيق رسالة تأكيد الحجز (مثل Booking) ============
def format_confirmation_message(booking):
    """تنسيق رسالة تأكيد الحجز"""

    checkin = datetime.strptime(booking["checkin_date"], "%Y-%m-%d")
    checkout = datetime.strptime(booking["checkout_date"], "%Y-%m-%d")

    nights_text = "ليلة واحدة" if booking["nights"] == 1 else f"{booking['nights']} ليالي"

    message = f"""
🏨 *تأكيد الحجز - {HOTEL_INFO['name']}*

━━━━━━━━━━━━━━━━━━━━━━

📋 *رقم الحجز:* `{booking['booking_id']}`
🔢 *رمز التأكيد:* `{booking['confirmation_code']}`

━━━━━━━━━━━━━━━━━━━━━━

🛏️ *تفاصيل الغرفة:*

   النوع: {booking['room_name']}
   تاريخ الوصول: {checkin.strftime('%d/%m/%Y')}
   تاريخ المغادرة: {checkout.strftime('%d/%m/%Y')}
   عدد الليالي: {nights_text}
   عدد الضيوف: {booking['guests_count']} أشخاص

🕐 *أوقات الوصول والمغادرة:*
   ✅ الوصول من: {booking['checkin_time']}
   ✅ المغادرة حتى: {booking['checkout_time']}

━━━━━━━━━━━━━━━━━━━━━━

👤 *معلومات النزيل:*

   الاسم: {booking['guest_name']}
   الهاتف: {booking['guest_phone']}
   البريد: {booking['guest_email']}

━━━━━━━━━━━━━━━━━━━━━━

💰 *تفاصيل السعر:*

   سعر الغرفة ({booking['nights']} ليالي): {booking['base_price']:,} ج.م
"""

    # إضافة الخدمات الإضافية
    if booking['extra_services']:
        from data.rooms import EXTRA_SERVICES
        message += "\n   📌 خدمات إضافية:\n"
        for service_id in booking['extra_services']:
            service = EXTRA_SERVICES.get(service_id)
            if service:
                message += f"      • {service['name']}: {service['price']} ج.م\n"

    message += f"""
   ─────────────────
   💵 *الإجمالي:* {booking['total_price']:,} ج.م
   💳 *الحالة:* {booking['status']}

━━━━━━━━━━━━━━━━━━━━━━

📍 *موقع الفندق:*
   {HOTEL_INFO['address']}
   📞 {HOTEL_INFO['phone']}

━━━━━━━━━━━━━━━━━━━━━━

📌 *ملاحظات:*
   • الدفع يتم عند الوصول
   • للإلغاء: تواصل قبل 24 ساعة
   • متطلبات خاصة: {booking['special_requests'] or 'لا توجد'}

━━━━━━━━━━━━━━━━━━━━━━

✅ *شكراً لحجزك معنا!*

🌐 موقعنا: {HOTEL_INFO['email']}
📱 واتساب: {HOTEL_INFO['whatsapp']}
"""

    return message

# ============ تنسيق استمارة الحجز (إنفوبكس ستايل) ============
def format_booking_form(booking):
    """تنسيق استمارة الحجز"""

    message = f"""
📋 *استمارة تأكيد الحجز*

━━━━━━━━━━━━━━━━━━━━━━

🔖 الحجز رقم: `{booking['booking_id']}`
🏨 الفندق: {HOTEL_INFO['name']}

━━━━━━━━━━━━━━━━━━━━━━

🛏️ الغرفة: {booking['room_name']}
📅 الوصول: {booking['checkin_date']}
📅 المغادرة: {booking['checkout_date']}
🌙 المدة: {booking['nights']} ليالي

━━━━━━━━━━━━━━━━━━━━━━

👤 النزيل: {booking['guest_name']}
📱 الهاتف: {booking['guest_phone']}
📧 البريد: {booking['guest_email']}

━━━━━━━━━━━━━━━━━━━━━━

💰 الإجمالي: *{booking['total_price']:,} ج.م*

━━━━━━━━━━━━━━━━━━━━━━

✅ للحجز:
   • الدفع عند الوصول
   • أو تحويل على رقم الفندق

📞 للتأكيد:
   واتساب: {HOTEL_INFO['whatsapp']}
   أو اتصل: {HOTEL_INFO['phone']}

━━━━━━━━━━━━━━━━━━━━━━

*احتفظ بهذه الرسالة كمرجع لحجزك*
"""

    return message

# ============ رسالة خاصة بالإفطار ============
def format_breakfast_message():
    """رسالة الإفطار"""

    message = """
🍳 *خدمة الإفطار*

⏰ التوقيت: 7:00 - 10:00 صباحاً
📍 المكان: مطعم الفندق (الطابق الأرضي)

🆓 مشمول في الحجز:
   • Buffet مفتوح
   • مشروبات ساخنة وباردة
   • فواكه طازجة
   • معجنات

👶 للأطفال:
   • تحت 6 سنوات: مجاناً
   • 6-12 سنة: نصف السعر

📞 للتعديل:
   اتصل比我们: 01234567890

*نتمنى لك إفطاراً سعيداً! 🌅*
"""

    return message

# ============ رسالة الوصول ============
def format_arrival_message():
    """رسالة الوصول"""

    message = f"""
🏨 *مرحباً بك في {HOTEL_INFO['name']}!*

📍 عنواننا: {HOTEL_INFO['address']}

📞 للتواصل:
   • هاتف: {HOTEL_INFO['phone']}
   • واتساب: {HOTEL_INFO['whatsapp']}

⏰ أوقات العمل:
   🏢 استقبال: 24 ساعة
   🍳 مطعم: 7 صباحاً - 11 مساءً
   🧹 housekeeping: 8 صباحاً - 8 مساءً

🔑 عند الوصول:
   1. توجه إلى الاستقبال
   2. اعرض رقم الحجز أو رمز التأكيد
   3. استلم المفتاح

🚗 موقف السيارات:
   متاح مجاناً للضيوف

💳 طرق الدفع:
   • نقداً (جنيه مصري)
   • بطاقة ائتمان
   • تحويل بنكي

*نتمنى لك إقامة سعيدة! 🌟*
"""

    return message

# ============ التحقق من الحجز ============
def get_booking(booking_id):
    """الحصول على بيانات حجز"""
    return bookings_db.get(booking_id)

def cancel_booking(booking_id):
    """إلغاء حجز"""
    if booking_id in bookings_db:
        bookings_db[booking_id]["status"] = BOOKING_STATUS["CANCELLED"]
        return True
    return False

def confirm_booking(booking_id):
    """تأكيد حجز"""
    if booking_id in bookings_db:
        bookings_db[booking_id]["status"] = BOOKING_STATUS["CONFIRMED"]
        return True
    return False

# ============ تقرير الحجوزات ============
def get_bookings_report():
    """تقرير الحجوزات"""

    total = len(bookings_db)
    pending = sum(1 for b in bookings_db.values() if b["status"] == BOOKING_STATUS["PENDING"])
    confirmed = sum(1 for b in bookings_db.values() if b["status"] == BOOKING_STATUS["CONFIRMED"])
    cancelled = sum(1 for b in bookings_db.values() if b["status"] == BOOKING_STATUS["CANCELLED"])

    total_revenue = sum(b["total_price"] for b in bookings_db.values() if b["status"] != BOOKING_STATUS["CANCELLED"])

    report = f"""
📊 *تقرير الحجوزات*

━━━━━━━━━━━━━━

📋 إجمالي الحجوزات: {total}
⏳ بانتظار التأكيد: {pending}
✅ مؤكدة: {confirmed}
❌ ملغاة: {cancelled}

💰 الإيراد الكلي: {total_revenue:,} ج.م

━━━━━━━━━━━━━━
"""

    return report