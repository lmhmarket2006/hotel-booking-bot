"""
قاعدة بيانات غرف الفندق
"""

# ============ أنواع الغرف والأسعار ============
ROOM_TYPES = {
    "studio_twin": {
        "name": "استوديو توأم",
        "name_en": "Studio Twin",
        "beds": 2,
        "bed_type": "توأم",
        "count": 5,
        "base_price": 800,  # السعر الأساسي (ج.م)
        "max_guests": 2,
        "size": "35 م²",
        "amenities": ["تكييف", "شاشة مسطحة", "واي فاي", "مطبخ صغير", "حمام خاص"],
        "description": "غرفة استوديو مع سريرين توأم"
    },
    "studio_king": {
        "name": "استوديو كينج",
        "name_en": "Studio King",
        "beds": 1,
        "bed_type": "كينج",
        "count": 8,
        "base_price": 900,
        "max_guests": 2,
        "size": "38 م²",
        "amenities": ["تكييف", "شاشة مسطحة", "واي فاي", "مطبخ صغير", "حمام خاص"],
        "description": "غرفة استوديو مع سرير كينج مريح"
    },
    "room_suite_twin": {
        "name": "غرفة و صالة توأم",
        "name_en": "Room & Living Twin",
        "beds": 2,
        "bed_type": "توأم + صالة",
        "count": 9,
        "base_price": 1200,
        "max_guests": 4,
        "size": "55 م²",
        "amenities": ["تكييف", "شاشة مسطحة", "واي فاي", "صالة", "مطبخ", "حمام خاص"],
        "description": "غرفة نوم + صالة مع سريرين توأم"
    },
    "room_suite_king": {
        "name": "غرفة و صالة كينج",
        "name_en": "Room & Living King",
        "beds": 1,
        "bed_type": "كينج + صالة",
        "count": 15,
        "base_price": 1400,
        "max_guests": 4,
        "size": "60 م²",
        "amenities": ["تكييف", "شاشة مسطحة", "واي فاي", "صالة", "مطبخ", "حمام خاص"],
        "description": "غرفة نوم + صالة مع سرير كينج"
    },
    "executive_suite": {
        "name": "جناح تنفيذي",
        "name_en": "Executive Suite",
        "beds": 1,
        "bed_type": "كينج",
        "count": 10,
        "base_price": 1800,
        "max_guests": 3,
        "size": "75 م²",
        "amenities": ["تكييف", "شاشة مسطحة", "واي فاي", "صالة واسعة", "مطبخ مجهز", "جاكوزي", "شرفة"],
        "description": "جناح تنفيذي فاخر مع جميع المرافق"
    },
    "family_suite": {
        "name": "جناح عائلي غرفتين و صالة",
        "name_en": "Family Suite 2BR",
        "beds": 3,
        "bed_type": "توأم + كينج + صالة",
        "count": 10,
        "base_price": 2500,
        "max_guests": 6,
        "size": "120 م²",
        "amenities": ["تكييف", "شاشتين مسطحتين", "واي فاي", "2 غرف نوم", "صالة كبيرة", "مطبخ مجهز", "2 حمام", "شرفة"],
        "description": "جناح عائلي كبير غرفتين + صالة"
    }
}

# ============ أسعار موسمية ============
SEASONAL_PRICES = {
    "high": 1.5,      # موسم عالي (أجازات)
    "medium": 1.25,   # موسم متوسط
    "low": 1.0        # موسم عادي
}

# ============ خدمات إضافية ============
EXTRA_SERVICES = {
    "breakfast": {"name": "إفطار", "price": 150},
    "airport_pickup": {"name": "استقبال من المطار", "price": 200},
    "late_checkout": {"name": "مغادرة متأخرة", "price": 200},
    "early_checkin": {"name": "وصول مبكر", "price": 150},
    "extra_bed": {"name": "سرير إضافي", "price": 100},
    "laundry": {"name": "خدمة غسيل", "price": 50},
    "parking": {"name": "موقف سيارات", "price": 50},
}

# ============ معلومات الفندق ============
HOTEL_INFO = {
    "name": "فندق المدينة",
    "address": "شارع المدينة، وسط البلد",
    "phone": "01234567890",
    "email": "info@hotel-city.com",
    "whatsapp": "201234567890",
}

# ============ وظائف مساعدة ============
def get_room_by_id(room_id):
    """الحصول على نوع غرفة بالـ ID"""
    return ROOM_TYPES.get(room_id)

def get_available_rooms():
    """قائمة الغرف المتاحة"""
    return [
        {"id": key, "name": data["name"], "count": data["count"]}
        for key, data in ROOM_TYPES.items()
    ]

def calculate_price(room_id, nights, season="low"):
    """حساب السعر"""
    room = get_room_by_id(room_id)
    if not room:
        return 0

    base = room["base_price"]
    multiplier = SEASONAL_PRICES.get(season, 1.0)
    total = base * nights * multiplier

    return int(total)

def format_room_info(room_id):
    """تنسيق معلومات الغرفة"""
    room = get_room_by_id(room_id)
    if not room:
        return "غير موجود"

    info = f"""
🏨 *{room['name']}*

📐 المساحة: {room['size']}
🛏️ السرير: {room['bed_type']}
👥 الحد الأقصى: {room['max_guests']} أشخاص
💰 السعر: {room['base_price']} ج.م / الليلة

📝 {room['description']}

✨ المرافق:
"""
    for amenity in room["amenities"]:
        info += f"   ✅ {amenity}\n"

    return info