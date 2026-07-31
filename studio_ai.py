# studio_ai.py - Studio AI Multilingual NLP & Database Querying Engine

import re
from datetime import datetime, date, timedelta
from sqlalchemy import func, or_
from database import db
from models import Customer, Booking, Package

# Define translation maps and dictionaries
TAMIL_UNICODE_PATTERN = re.compile(r'[\u0b80-\u0bff]')

# Standard vocabulary for intent mapping
VOCAB = {
    'booking': ['booking', 'bookings', 'boking', 'bokking', 'boooking', 'bookin', 'reservation', 'event', 'events', 'order', 'orders', 'vivasayam', 'function', 'functions', 'புக்கிங்', 'புக்கிங்குகள்', 'பதிவு', 'வராதவாறு'],
    'customer': ['customer', 'customers', 'custmer', 'costomer', 'client', 'clients', 'person', 'people', 'nbar', 'aal', 'வாடிக்கையாளர்', 'வாடிக்கையாளர்கள்', 'நபர்'],
    'revenue': ['revenue', 'income', 'collection', 'collectione', 'earning', 'earnings', 'motha panam', 'panam', 'kasu', 'varumani', 'amount', 'total amount', 'வருவாய்', 'வருமானம்', 'தொகை', 'பணம்', 'வசூல்'],
    'balance': ['balance', 'pending amount', 'remaining', 'remaining payment', 'balance amount', 'balance payment', 'meethi', 'meedi', 'balance panam', 'மீதி', 'மீதித் தொகை', 'பாக்கி'],
    'advance': ['advance', 'advance amount', 'advance payment', 'paid', 'paid amount', 'paid payment', 'advanc', 'முன்பணம்', 'அட்வான்ஸ்'],
    'pending_work': ['pending', 'not finished', 'not completed', 'remaining work', 'editing status', 'work status', 'pending work', 'velai', 'mudiyama', 'balance work', 'வேலை', 'முடிவடையாத', 'நிலுவையில்'],
    'album_ready': ['album ready', 'album status', 'finished album', 'album finished', 'album ready aa', 'album details', 'album list', 'album ready list', 'ஆல்பம்', 'ஆல்பம் ரெடி'],
    'delivered': ['delivered', 'completed', 'finished', 'mudinjucha', 'mudinjathu', 'delivery', 'delivery status', 'delivery details', 'முடிந்தது', 'டெலிவரி', 'நிறைவடைந்தது'],
    'today': ['today', 'iniku', 'innaiku', 'indru', 'indha naal', 'iniki', 'inniki', 'இன்று', 'இன்றைய', 'இன்னைக்கு'],
    'tomorrow': ['tomorrow', 'naalaiku', 'nalaiku', 'naalai', 'naaliku', 'நாளை', 'நாளைய', 'நாளைக்கு'],
    'yesterday': ['yesterday', 'nethu', 'netru', 'nethiki', 'nethiki list', 'நேற்று', 'நேற்றைய', 'நேத்திக்கு'],
    'upcoming': ['upcoming', 'adutha', 'varugira', 'next', 'future'],
    'past': ['past', 'pona', 'mudindha', 'old', 'previous'],
    'wedding': ['wedding', 'marriage', 'nichayathartham', 'engagement', 'kalyanam', 'niscayathartham', 'nichayathartahm', 'திருமணம்', 'கல்யாணம்', 'நிச்சயதார்த்தம்'],
    'birthday': ['birthday', 'bday', 'porandha naal', 'pirandhanaal', 'birthday function', 'பிறந்தநாள்'],
}

def clean_text(text):
    """Normalize text: lowercase, remove punctuation, reduce duplicate letters (e.g. oo -> o, kk -> k)."""
    if not text:
        return ""
    text = text.lower().strip()
    # Replace common Tamil/Tanglish double letters for easier matching
    text = re.sub(r'kk+', 'k', text)
    text = re.sub(r'oo+', 'o', text)
    text = re.sub(r'uu+', 'u', text)
    text = re.sub(r'ee+', 'e', text)
    text = re.sub(r'aa+', 'a', text)
    text = re.sub(r'th+', 'th', text)
    text = re.sub(r'r+', 'r', text)
    text = re.sub(r'll+', 'l', text)
    text = re.sub(r'[?.!,:;\(\)\-\"\'\/]', ' ', text)
    return ' '.join(text.split())

CLEANED_VOCAB = {key: [clean_text(w) for w in val] for key, val in VOCAB.items()}

# Helper to build dynamic ignore list from vocabulary and common stop words
NORMALIZED_VOCAB_WORDS = set()
for category, word_list in CLEANED_VOCAB.items():
    for word in word_list:
        NORMALIZED_VOCAB_WORDS.add(word)
        for w in word.split():
            NORMALIZED_VOCAB_WORDS.add(w)

COMMON_IGNORES = {
    'show', 'find', 'search', 'get', 'view', 'list', 'details', 'detail', 'info', 'information', 'history',
    'phone', 'number', 'email', 'address', 'status', 'of', 'for', 'who', 'is', 'what', 'the', 'a', 'an',
    'sollu', 'kaatu', 'panna', 'pannu', 'enna', 'aala', 'kaatu', 'evlo', 'yevlo', 'iruku', 'irukku', 'count',
    'how', 'many', 'total', 'motha', 'ethana', 'எவ்வளவு', 'எத்தனை', 'மொத்த', 'சொல்லு', 'காட்டு'
}
NORMALIZED_IGNORE = {clean_text(w) for w in COMMON_IGNORES}.union(NORMALIZED_VOCAB_WORDS)


categoriesList = [
    "Wedding", "Reception", "Engagement", "Birthday", "Baby Shoot",
    "Maternity", "Corporate", "Graduation", "Temple Events",
    "Outdoor Shoot", "Fashion Shoot", "Pre Wedding"
]


def detect_language(text):
    """Detect if the language is Tamil (Unicode), Tanglish, or English."""
    if TAMIL_UNICODE_PATTERN.search(text):
        return 'tamil'
    
    # Check for common Tanglish words
    tanglish_words = [clean_text(w) for w in [
        'iniku', 'innaiku', 'naalaiku', 'nethu', 'evlo', 'iruku', 'irukka', 'sollu', 
        'motha', 'ethana', 'pannu', 'mudinjucha', 'nichayathartham', 'panam', 'kasu',
        'meethi', 'meedi', 'kalyanam', 'velai', 'yevlo', 'aala', 'kaatu', 'irukku', 'enna'
    ]]
    cleaned = clean_text(text)
    words = cleaned.split()
    if any(tw in words or any(tw in w for w in words) for tw in tanglish_words):
        return 'tanglish'
    
    return 'english'

def contains_any(cleaned_text, word_list):
    """Check if the cleaned text contains any word or phrase from the list."""
    words = cleaned_text.split()
    for item in word_list:
        if ' ' in item:
            if item in cleaned_text:
                return True
        else:
            if item in words:
                return True
    return False

def extract_phone(text):
    """Extract a phone number (sequence of digits) from the text."""
    match = re.search(r'\b\d{8,15}\b', text)
    return match.group(0) if match else None

def extract_customer_name(cleaned_text, lang):
    """Attempt to extract customer name by looking at words that are not part of common vocabulary."""
    words = cleaned_text.split()
    potential_names = [w for w in words if w not in NORMALIZED_IGNORE and len(w) > 2]
    return potential_names[0] if potential_names else None

def format_currency(val):
    if val is None:
        return "₹0.00"
    return f"₹{float(val):,.2f}"

def process_message(message):
    """
    Main entry point: analyzes the user message, queries the database, 
    and returns a structured reply along with query details.
    """
    # 1. Determine Language
    lang = detect_language(message)
    cleaned = clean_text(message)
    
    # Out of scope detection: If the query has absolutely nothing to do with studio concepts
    raw_studio_keywords = [
        'booking', 'customer', 'client', 'revenue', 'income', 'collection', 'payment', 'advance', 'balance',
        'event', 'wedding', 'marriage', 'birthday', 'engagement', 'shoot', 'album', 'editing', 'delivery', 
        'pending', 'completed', 'status', 'detail', 'history', 'list', 'count', 'show', 'find', 'search',
        # Tamil/Tanglish variants
        'iruku', 'irukku', 'evlo', 'yevlo', 'sollu', 'kaatu', 'motha', 'ethana', 'kalyanam', 'iniku', 'innaiku',
        'naalaiku', 'nethu', 'netru', 'indru', 'panam', 'kasu', 'velai', 'meethi', 'meedi', 'nichaya', 'porandha', 
        'pirandha', 'mudinjucha', 'boking', 'bokking', 'custmer', 'costomer', 'photo', 'video', 'cinematic',
        # Tamil Unicode keywords
        'புக்கிங்', 'பதிவு', 'வாடிக்கையாளர்', 'வருவாய்', 'மீதி', 'முன்பணம்', 'திருமணம்', 'பிறந்தநாள்', 
        'எடிட்டிங்', 'ஆல்பம்', 'டெலிவரி', 'இன்று', 'நாளை', 'நேற்று', 'எவ்வளவு', 'எத்தனை', 'மொத்த', 'பட்டியல்'
    ]
    studio_keywords = [clean_text(kw) for kw in raw_studio_keywords]
    
    # Check if any studio keyword is present. If not, and the prompt doesn't contain a phone number or specific customer name pattern,
    # trigger the out-of-scope handler.
    has_studio_keyword = any(kw in cleaned for kw in studio_keywords)
    phone_extracted = extract_phone(message)
    
    if not has_studio_keyword and not phone_extracted and len(cleaned.split()) > 1:
        # Check if they are asking an unrelated generic question
        if lang == 'tamil':
            return {
                'reply': "என்னால் புகைப்பட ஸ்டுடியோ மேலாண்மை கணினி (Photo Studio Management System) தொடர்பான கேள்விகளுக்கு மட்டுமே உதவ முடியும்.",
                'language': lang
            }
        elif lang == 'tanglish':
            return {
                'reply': "Ennal Photo Studio Management System pathina kelvigaluku mattum thaan badhil solla mudiyum.",
                'language': lang
            }
        else:
            return {
                'reply': "I can help only with questions related to the Photo Studio Management System.",
                'language': lang
            }

    # 2. Extract Date Filters
    today_date = date.today()
    date_filter = None
    date_label = ""
    date_label_ta = ""
    date_label_tang = ""
    
    if contains_any(cleaned, CLEANED_VOCAB['today']):
        date_filter = today_date
        date_label = "today"
        date_label_ta = "இன்றைய"
        date_label_tang = "iniku"
    elif contains_any(cleaned, CLEANED_VOCAB['tomorrow']):
        date_filter = today_date + timedelta(days=1)
        date_label = "tomorrow"
        date_label_ta = "நாளைய"
        date_label_tang = "naalaiku"
    elif contains_any(cleaned, CLEANED_VOCAB['yesterday']):
        date_filter = today_date - timedelta(days=1)
        date_label = "yesterday"
        date_label_ta = "நேற்றைய"
        date_label_tang = "nethu"

    # 3. Extract Event Filters
    event_filter = None
    event_label = ""
    if contains_any(cleaned, CLEANED_VOCAB['wedding']):
        event_filter = 'Wedding'
        event_label = "Wedding"
    elif contains_any(cleaned, CLEANED_VOCAB['birthday']):
        event_filter = 'Birthday'
        event_label = "Birthday"

    # 4. Extract Status Filters
    status_filter = None
    status_label = ""
    if contains_any(cleaned, CLEANED_VOCAB['album_ready']):
        status_filter = 'Album Ready'
        status_label = "Album Ready"
    elif contains_any(cleaned, CLEANED_VOCAB['delivered']):
        status_filter = 'Delivered'
        status_label = "Delivered"
    elif contains_any(cleaned, CLEANED_VOCAB['pending_work']) or 'editing' in cleaned:
        if 'editing' in cleaned:
            status_filter = 'Editing'
            status_label = "Editing"
        else:
            # Pending means not Delivered
            status_filter = 'Pending'
            status_label = "Pending"

    # -------------------------------------------------------------------------
    # Intent 1: Revenue / Income / Balance / Advance (Payment queries)
    # -------------------------------------------------------------------------
    is_payment = contains_any(cleaned, CLEANED_VOCAB['revenue']) or contains_any(cleaned, CLEANED_VOCAB['balance']) or contains_any(cleaned, CLEANED_VOCAB['advance']) or 'pending' in cleaned
    
    if is_payment:
        query = db.session.query(
            func.sum(Booking.total_amount).label('total'),
            func.sum(Booking.advance_amount).label('advance'),
            func.sum(Booking.balance_amount).label('balance')
        )
        
        # Apply filters
        if date_filter:
            query = query.filter(Booking.event_date == date_filter)
        if event_filter:
            query = query.filter(Booking.event_type.ilike(f'%{event_filter}%'))
        if status_filter:
            if status_filter == 'Pending':
                query = query.filter(Booking.status != 'Delivered')
            else:
                query = query.filter(Booking.status == status_filter)

        res = query.first()
        total_val = res.total or 0.0
        advance_val = res.advance or 0.0
        balance_val = res.balance or 0.0
        
        # Decide which field to highlight
        if contains_any(cleaned, CLEANED_VOCAB['balance']) or 'pending' in cleaned or 'balance' in cleaned:
            field = 'balance'
            amount_str = format_currency(balance_val)
        elif contains_any(cleaned, CLEANED_VOCAB['advance']):
            field = 'advance'
            amount_str = format_currency(advance_val)
        else:
            field = 'revenue'
            amount_str = format_currency(total_val)

        # Generate Responses
        filter_desc = f" ({event_label})" if event_label else ""
        if date_label:
            filter_desc += f" for {date_label}"
            
        if lang == 'tamil':
            name_map = {'revenue': 'மொத்த வருவாய்/தொகை', 'advance': 'முன்பணம்', 'balance': 'மீதித் தொகை'}
            desc_ta = f"{date_label_ta} {name_map[field]}{filter_desc}"
            reply = f"{desc_ta}: **{amount_str}**."
        elif lang == 'tanglish':
            name_map = {'revenue': 'motha revenue', 'advance': 'advance amount', 'balance': 'balance amount'}
            desc_tang = f"{date_label_tang} {name_map[field]}{filter_desc}"
            reply = f"{desc_tang} evlo-nu pattha: **{amount_str}**."
        else:
            name_map = {'revenue': 'Total revenue', 'advance': 'Advance amount paid', 'balance': 'Remaining balance amount'}
            reply = f"{name_map[field]}{filter_desc}: **{amount_str}**."
            
        return {
            'reply': reply,
            'language': lang,
            'sql': f"SELECT SUM({'total_amount' if field == 'revenue' else 'advance_amount' if field == 'advance' else 'balance_amount'}) FROM bookings WHERE event_date = '{date_filter or ''}';"
        }

    # -------------------------------------------------------------------------
    # Intent 2: Customer Search / Phone Lookup / Customer History
    # -------------------------------------------------------------------------
    customer_intent = contains_any(cleaned, CLEANED_VOCAB['customer']) or 'phone' in cleaned or 'number' in cleaned
    name_extracted = extract_customer_name(cleaned, lang) if not phone_extracted else None
    
    if phone_extracted or (name_extracted and customer_intent) or (name_extracted and len(cleaned.split()) <= 4):
        # We have a specific search query
        cust_query = Customer.query
        if phone_extracted:
            cust_query = cust_query.filter(Customer.phone.like(f'%{phone_extracted}%'))
        elif name_extracted:
            cust_query = cust_query.filter(Customer.customer_name.ilike(f'%{name_extracted}%'))
            
        customers = cust_query.limit(3).all()
        
        if not customers:
            if lang == 'tamil':
                reply = "அந்த விவரங்களுடன் எந்தவொரு வாடிக்கையாளரும் தரவுத்தளத்தில் கண்டறியப்படவில்லை."
            elif lang == 'tanglish':
                reply = "Antha details-oda entha customer-um database-la illa."
            else:
                reply = "I couldn't find that customer in the database."
            return {'reply': reply, 'language': lang}
            
        # Get detailed bookings for the first matching customer
        cust = customers[0]
        bookings = Booking.query.filter(Booking.customer_id == cust.customer_id).all()
        booking_count = len(bookings)
        
        # Details representation
        details_en = f"**Customer Details:**\n- **Name:** {cust.customer_name}\n- **Phone:** {cust.phone}\n- **Email:** {cust.email or 'N/A'}\n- **Address:** {cust.address or 'N/A'}\n- **Total Bookings:** {booking_count}"
        details_ta = f"**வாடிக்கையாளர் விவரங்கள்:**\n- **பெயர்:** {cust.customer_name}\n- **தொலைபேசி:** {cust.phone}\n- **மின்னஞ்சல்:** {cust.email or 'இல்லை'}\n- **முகவரி:** {cust.address or 'இல்லை'}\n- **மொத்த புக்கிங்:** {booking_count}"
        details_tang = f"**Customer Details:**\n- **Name:** {cust.customer_name}\n- **Phone:** {cust.phone}\n- **Email:** {cust.email or 'N/A'}\n- **Address:** {cust.address or 'N/A'}\n- **Total Bookings:** {booking_count}"
        
        if booking_count > 0:
            details_en += "\n\n**Bookings:**"
            details_ta += "\n\n**புக்கிங் விவரங்கள்:**"
            details_tang += "\n\n**Bookings list:**"
            for b in bookings[:3]:
                date_str = b.event_date.strftime('%d-%b-%Y')
                details_en += f"\n- {b.event_type} on {date_str} ({b.status}) - Total: {format_currency(b.total_amount)}, Balance: {format_currency(b.balance_amount)}"
                details_ta += f"\n- {date_str}-ல் {b.event_type} ({b.status}) - மொத்தம்: {format_currency(b.total_amount)}, மீதி: {format_currency(b.balance_amount)}"
                details_tang += f"\n- {b.event_type} ({date_str}) ({b.status}) - Total: {format_currency(b.total_amount)}, Balance: {format_currency(b.balance_amount)}"
            if booking_count > 3:
                details_en += f"\n- *and {booking_count - 3} more...*"
                details_ta += f"\n- *மேலும் {booking_count - 3} புக்கிங்குகள்...*"
                details_tang += f"\n- *and {booking_count - 3} more...*"
                
        reply = details_ta if lang == 'tamil' else details_tang if lang == 'tanglish' else details_en
        return {
            'reply': reply,
            'language': lang,
            'sql': f"SELECT * FROM customers WHERE customer_name LIKE '%{name_extracted or phone_extracted}%' LIMIT 1;"
        }

    # -------------------------------------------------------------------------
    # Intent 3: Booking Count / Statistics
    # -------------------------------------------------------------------------
    is_count_query = contains_any(cleaned, CLEANED_VOCAB['booking']) and (
        'count' in cleaned or 'motha' in cleaned or 'ethana' in cleaned or 'no of' in cleaned or 
        'how many' in cleaned or 'iruka' in cleaned or 'irukka' in cleaned or 'number' in cleaned or
        'எண்ணிக்கை' in cleaned or 'எவ்வளவு' in cleaned or 'எத்தனை' in cleaned or 'மொத்த' in cleaned
    ) or (cleaned in ['booking evlo', 'booking count', 'booking details', 'boking count', 'bokking count'])
    
    if is_count_query or contains_any(cleaned, CLEANED_VOCAB['booking']):
        query = Booking.query
        
        # Apply filters
        if date_filter:
            query = query.filter(Booking.event_date == date_filter)
        if event_filter:
            query = query.filter(Booking.event_type.ilike(f'%{event_filter}%'))
        if status_filter:
            if status_filter == 'Pending':
                query = query.filter(Booking.status != 'Delivered')
            else:
                query = query.filter(Booking.status == status_filter)

        count_val = query.count()
        
        # Generate description label
        filter_parts = []
        if date_label:
            filter_parts.append(date_label)
        if event_label:
            filter_parts.append(event_label)
        if status_label:
            filter_parts.append(status_label)
            
        desc = " ".join(filter_parts) or "overall"
        
        # Formatting language replies
        if lang == 'tamil':
            status_desc_ta = {
                'Pending': 'முடிவடையாத', 'Delivered': 'டெலிவரி செய்யப்பட்ட', 
                'Album Ready': 'ஆல்பம் தயாரான', 'Editing': 'எடிட்டிங்கில் உள்ள', '': ''
            }.get(status_label, status_label)
            
            event_desc_ta = {'Wedding': 'திருமண', 'Birthday': 'பிறந்தநாள்', '': ''}.get(event_label, event_label)
            
            date_prefix = date_label_ta if date_label_ta else "மொத்த"
            reply = f"{date_prefix} {status_desc_ta} {event_desc_ta} புக்கிங் எண்ணிக்கை: **{count_val}**."
        elif lang == 'tanglish':
            status_desc_tang = {
                'Pending': 'pending', 'Delivered': 'delivery mudinja', 
                'Album Ready': 'album ready-ஆன', 'Editing': 'editing-la irukura', '': ''
            }.get(status_label, status_label)
            
            event_desc_tang = {'Wedding': 'wedding', 'Birthday': 'birthday', '': ''}.get(event_label, event_label)
            
            date_prefix = date_label_tang if date_label_tang else "motha"
            reply = f"{date_prefix} {status_desc_tang} {event_desc_tang} booking count evlo-nu pattha: **{count_val}**."
        else:
            status_desc_en = f"{status_label} " if status_label else ""
            event_desc_en = f"{event_label} " if event_label else ""
            date_desc_en = f"for {date_label}" if date_label else ""
            reply = f"Total {status_desc_en}{event_desc_en}bookings {date_desc_en}: **{count_val}**."
            
        # If they asked for booking details/listings rather than just a number:
        show_list = 'list' in cleaned or 'details' in cleaned or 'show' in cleaned or 'upcoming' in cleaned or contains_any(cleaned, CLEANED_VOCAB['upcoming']) or contains_any(cleaned, CLEANED_VOCAB['yesterday']) or contains_any(cleaned, CLEANED_VOCAB['tomorrow']) or contains_any(cleaned, CLEANED_VOCAB['today'])
        if show_list and count_val > 0:
            bookings_list = query.join(Customer).order_by(Booking.event_date.asc()).limit(5).all()
            reply += "\n\n"
            if lang == 'tamil':
                reply += "**புக்கிங் பட்டியல்:**"
                for b in bookings_list:
                    reply += f"\n- {b.event_date.strftime('%d-%b-%Y')} அன்று {b.customer.customer_name}-க்கு **{b.event_type}** ({b.status}) - {format_currency(b.total_amount)}"
            elif lang == 'tanglish':
                reply += "**Bookings list:**"
                for b in bookings_list:
                    reply += f"\n- {b.event_date.strftime('%d-%b-%Y')} - {b.customer.customer_name}-oda **{b.event_type}** ({b.status}) - {format_currency(b.total_amount)}"
            else:
                reply += "**Recent Bookings Details:**"
                for b in bookings_list:
                    reply += f"\n- {b.event_date.strftime('%d-%b-%Y')} &mdash; {b.customer.customer_name}'s **{b.event_type}** ({b.status}) &mdash; {format_currency(b.total_amount)}"
                    
        return {
            'reply': reply,
            'language': lang,
            'sql': f"SELECT COUNT(*) FROM bookings WHERE event_date = '{date_filter or ''}';"
        }

    # -------------------------------------------------------------------------
    # Intent 4: Customer Count (overall)
    # -------------------------------------------------------------------------
    if contains_any(cleaned, CLEANED_VOCAB['customer']):
        cust_count = Customer.query.count()
        if lang == 'tamil':
            reply = f"தரவுத்தளத்தில் உள்ள மொத்த வாடிக்கையாளர்களின் எண்ணிக்கை: **{cust_count}**."
        elif lang == 'tanglish':
            reply = f"Motha customer count evlo-nu pattha: **{cust_count}**."
        else:
            reply = f"Total number of customers in the database: **{cust_count}**."
            
        return {
            'reply': reply,
            'language': lang,
            'sql': "SELECT COUNT(*) FROM customers;"
        }

    # -------------------------------------------------------------------------
    # Fallback / Out of scope
    # -------------------------------------------------------------------------
    if lang == 'tamil':
        reply = "மன்னிக்கவும், தாங்கள் கேட்ட தகவல் தரவுத்தளத்தில் கண்டறியப்படவில்லை அல்லது கேள்வி தெளிவாக இல்லை."
    elif lang == 'tanglish':
        reply = "Sorry, neenga ketta information database-la illa or kelvi clear-aa illa."
    else:
        reply = "I couldn't find that information in the database."
        
    return {
        'reply': reply,
        'language': lang
    }


def extract_date(text):
    """Helper to extract a date from a text string in various formats."""
    # Pattern 1: YYYY-MM-DD
    match_iso = re.search(r'\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b', text)
    if match_iso:
        try:
            return date(int(match_iso.group(1)), int(match_iso.group(2)), int(match_iso.group(3)))
        except ValueError:
            pass
            
    # Pattern 2: DD/MM/YYYY or DD-MM-YYYY
    match_dmy = re.search(r'\b(\d{1,2})[-/](\d{1,2})[-/](\d{4})\b', text)
    if match_dmy:
        try:
            return date(int(match_dmy.group(3)), int(match_dmy.group(2)), int(match_dmy.group(1)))
        except ValueError:
            pass
            
    # Pattern 3: DD-Month-YYYY or DD Month YYYY (e.g. 25-Dec-2026 or 25 Dec 2026)
    match_word = re.search(r'\b(\d{1,2})[-/ ]([a-zA-Z]{3,9})[-/ ](\d{4})\b', text)
    if match_word:
        day_str, month_str, year_str = match_word.groups()
        months_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
            'january': 1, 'february': 2, 'march': 3, 'april': 4, 'june': 6,
            'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12
        }
        m_key = month_str.lower()
        if m_key in months_map:
            try:
                return date(int(year_str), months_map[m_key], int(day_str))
            except ValueError:
                pass
                
    return None



def extract_date(text):
    """Helper to extract a date from a text string in various formats."""
    # Pattern 1: YYYY-MM-DD
    match_iso = re.search(r'\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b', text)
    if match_iso:
        try:
            return date(int(match_iso.group(1)), int(match_iso.group(2)), int(match_iso.group(3)))
        except ValueError:
            pass
            
    # Pattern 2: DD/MM/YYYY or DD-MM-YYYY
    match_dmy = re.search(r'\b(\d{1,2})[-/](\d{1,2})[-/](\d{4})\b', text)
    if match_dmy:
        try:
            return date(int(match_dmy.group(3)), int(match_dmy.group(2)), int(match_dmy.group(1)))
        except ValueError:
            pass
            
    # Pattern 3: DD-Month-YYYY or DD Month YYYY (e.g. 25-Dec-2026 or 25 Dec 2026)
    match_word = re.search(r'\b(\d{1,2})[-/ ]([a-zA-Z]{3,9})[-/ ](\d{4})\b', text)
    if match_word:
        day_str, month_str, year_str = match_word.groups()
        months_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
            'january': 1, 'february': 2, 'march': 3, 'april': 4, 'june': 6,
            'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12
        }
        m_key = month_str.lower()
        if m_key in months_map:
            try:
                return date(int(year_str), months_map[m_key], int(day_str))
            except ValueError:
                pass

    # Pattern 4: Month DD or DD Month (e.g., "July 15" or "15 July")
    match_month_day = re.search(r'\b([a-zA-Z]{3,9})[-/ ](\d{1,2})\b', text)
    match_day_month = re.search(r'\b(\d{1,2})[-/ ]([a-zA-Z]{3,9})\b', text)
    
    day_val = None
    month_str = None
    
    if match_month_day:
        month_str, day_str = match_month_day.groups()
        if day_str.isdigit():
            day_val = int(day_str)
    elif match_day_month:
        day_str, month_str = match_day_month.groups()
        if day_str.isdigit():
            day_val = int(day_str)
            
    if day_val and month_str:
        months_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
            'january': 1, 'february': 2, 'march': 3, 'april': 4, 'june': 6,
            'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12
        }
        m_key = month_str.lower()
        if m_key in months_map:
            month_val = months_map[m_key]
            today_date = date.today()
            # Try current year (2026) first, fallback to next year if date has passed
            try:
                candidate = date(today_date.year, month_val, day_val)
                if candidate < today_date:
                    candidate = date(today_date.year + 1, month_val, day_val)
                return candidate
            except ValueError:
                pass
                
    return None


def check_next_available_dates(target_date):
    """Find the next 3 available dates starting from target_date."""
    available = []
    current = target_date + timedelta(days=1)
    for _ in range(30):  # Safety limit
        if len(available) >= 3:
            break
        count = Booking.query.filter_by(event_date=current).count()
        if count == 0:
            available.append(current.strftime('%d-%b-%Y'))
        current += timedelta(days=1)
    return ", ".join(available)


def format_package_details(category, tier=None):
    """Fetch package options dynamically from the SQL database and format response."""
    from models import Package
    # Look for category
    query = Package.query.filter(Package.category.ilike(f'%{category}%'))
    if tier:
        query = query.filter(Package.name.ilike(f'%{tier}%'))
    packages = query.all()
    
    if not packages:
        return None
        
    lines = []
    for pkg in packages:
        lines.append(f"📦 **{pkg.name}**")
        lines.append(f"- **Price**: Rs. {int(pkg.price):,}")
        lines.append(f"- **Duration**: {pkg.duration}")
        lines.append(f"- **Rating**: {pkg.rating}★")
        lines.append(f"- **Inclusions**: {pkg.inclusions}")
        if pkg.details:
            lines.append(f"- **Details**: {pkg.details}")
        lines.append("")
    return "\n".join(lines)


def process_public_message(message, state=None):
    """
    Process client-facing public chatbot queries.
    Enforces out-of-scopeguards, conversational booking collection steps, and database-driven details.
    """
    if state is None:
        state = {}
        
    cleaned = clean_text(message)
    lang = detect_language(message)
    
    # -------------------------------------------------------------------------
    # 1. Out-of-Scope Interception Guard
    # -------------------------------------------------------------------------
    out_of_scope_keywords = [
        'election', 'minister', 'dmk', 'admk', 'bjp', 'politics', 'government', 'modi', 'biden', 'trump',
        'medicine', 'disease', 'doctor', 'treatment', 'vaccine', 'fever', 'cough', 'cancer', 'health',
        'python', 'javascript', 'html', 'css', 'programming', 'code', 'loop', 'function', 'class', 'compile', 'sql'
    ]
    if any(kw in cleaned.split() or kw in cleaned for kw in out_of_scope_keywords):
        return {
            'reply': "I can assist only with Photo Studio related enquiries. Thank you for choosing our Photo Studio.",
            'language': lang
        }

    # -------------------------------------------------------------------------
    # 2. Conversational Booking Flow (State Machine)
    # -------------------------------------------------------------------------
    step = state.get('booking_step')
    if step:
        booking_data = state.setdefault('booking_data', {})
        
        # Step 1: Collect Name
        if step == 'name':
            booking_data['customer_name'] = message.strip()
            state['booking_step'] = 'phone'
            reply = f"Thank you, {booking_data['customer_name']}. What is your phone number?"
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            
        # Step 2: Collect Phone
        elif step == 'phone':
            digits = re.sub(r'\D', '', message)
            if len(digits) < 8 or len(digits) > 15:
                reply = "Please enter a valid phone number (digits only)."
                return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            booking_data['phone'] = digits
            state['booking_step'] = 'event_type'
            reply = "Got it. What type of event is this? (Wedding, Reception, Birthday, Baby Shoot, Maternity, Corporate, etc.)"
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            
        # Step 3: Collect Event Type
        elif step == 'event_type':
            event_input = message.strip()
            # Try to match with standard categories
            matched_cat = 'Wedding'
            for cat in categoriesList:
                if cat.lower() in event_input.lower():
                    matched_cat = cat
                    break
            booking_data['event_type'] = matched_cat
            state['booking_step'] = 'event_date'
            reply = f"Understood. Event Type set to **{matched_cat}**. What is the date of the event? (e.g. YYYY-MM-DD or 25 Dec 2026)"
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            
        # Step 4: Collect Event Date & Check Availability
        elif step == 'event_date':
            extracted_dt = extract_date(message)
            if not extracted_dt:
                reply = "Please specify a valid date (e.g. 2026-12-25 or July 15)."
                return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
                
            # Check availability in booking database
            existing_bookings = Booking.query.filter_by(event_date=extracted_dt).count()
            if existing_bookings > 0:
                nearby = check_next_available_dates(extracted_dt)
                reply = f"Sorry, that date is already booked. Here are nearby available dates: **{nearby}**. Please specify another date."
                return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
                
            booking_data['event_date'] = extracted_dt.strftime('%Y-%m-%d')
            state['booking_step'] = 'event_time'
            reply = f"Great! **{extracted_dt.strftime('%d-%b-%Y')}** is available. What time is the event scheduled?"
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            
        # Step 5: Collect Time
        elif step == 'event_time':
            booking_data['event_time'] = message.strip()
            state['booking_step'] = 'event_location'
            reply = "What is the event location/venue?"
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            
        # Step 6: Collect Location
        elif step == 'event_location':
            booking_data['venue'] = message.strip()
            state['booking_step'] = 'package'
            reply = "Which package tier would you like? (Silver, Gold, or Platinum)"
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            
        # Step 7: Collect Package Tier
        elif step == 'package':
            tier_input = message.strip().lower()
            matched_tier = 'Gold'
            if 'silver' in tier_input:
                matched_tier = 'Silver'
            elif 'platinum' in tier_input or 'diamond' in tier_input:
                matched_tier = 'Platinum'
                
            booking_data['package_type'] = matched_tier
            state['booking_step'] = 'budget'
            reply = f"Package tier set to **{matched_tier}**. What is your approximate budget?"
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
            
        # Step 8: Collect Budget & Complete Submission
        elif step == 'budget':
            booking_data['budget'] = message.strip()
            
            # Submit to database
            from models import Customer, Booking, Package
            from database import db
            
            try:
                # Find or create customer
                customer = Customer.query.filter_by(phone=booking_data['phone']).first()
                if not customer:
                    customer = Customer(
                        customer_name=booking_data['customer_name'],
                        phone=booking_data['phone'],
                        email=booking_data.get('email')
                    )
                    db.session.add(customer)
                    db.session.flush()
                
                # Fetch rate from Package db table
                pkg = Package.query.filter_by(
                    category=booking_data['event_type'], 
                    name=f"{booking_data['event_type']} {booking_data['package_type']}"
                ).first()
                
                price = pkg.price if pkg else 29999
                
                # Create Booking
                event_date = datetime.strptime(booking_data['event_date'], '%Y-%m-%d').date()
                venue_details = f"{booking_data['venue']} (Time: {booking_data['event_time']}, Budget: {booking_data['budget']})"
                
                new_booking = Booking(
                    customer_id=customer.customer_id,
                    event_type=booking_data['event_type'],
                    event_date=event_date,
                    venue=venue_details,
                    package_type=booking_data['package_type'],
                    total_amount=price,
                    advance_amount=0.00,
                    balance_amount=price,
                    status='Booked'
                )
                db.session.add(new_booking)
                db.session.commit()
                
                # Reset state
                state.clear()
                
                reply = "Thank you. Your enquiry has been recorded. Our studio team will contact you shortly."
                return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
                
            except Exception as e:
                db.session.rollback()
                state.clear()
                reply = "Sorry, I couldn't record that booking due to a database issue. Our studio team will help you."
                return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 3. Check for Booking Initiation Triggers
    # -------------------------------------------------------------------------
    booking_triggers = ['book', 'booking', 'reserve', 'appointment', 'பதிவு', 'முன்பதிவு']
    if any(trigger in cleaned for trigger in booking_triggers):
        state['booking_step'] = 'name'
        state['booking_data'] = {}
        reply = "Sure, let's gather your event details. May I know your full name?"
        return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 4. Check for Order Tracking queries
    # -------------------------------------------------------------------------
    track_keywords = ['status', 'track', 'album', 'order', 'delivery eppo', 'status enna', 'delivery epo', 'evlo naal', 'நிலை']
    if any(kw in cleaned for kw in track_keywords) or re.search(r'\bcm\d+\b', cleaned) or re.search(r'\b\d{4,}\b', cleaned):
        # Extract Booking ID digits
        booking = None
        digits_match = re.search(r'\d+', message)
        if digits_match:
            digits_str = digits_match.group(0)
            # Try exact id, or remove prefix CM
            booking_id_val = int(digits_str[-5:]) if len(digits_str) > 4 else int(digits_str)
            booking = Booking.query.get(booking_id_val)
            
        # Fallback: check by phone number in the message
        phone_no = extract_phone(message)
        if not booking and phone_no:
            customer = Customer.query.filter_by(phone=phone_no).first()
            if customer and customer.bookings:
                booking = customer.bookings[-1]  # Get latest booking
                
        if booking:
            formatted_id = f"CM{booking.created_at.year}{booking.booking_id:05d}"
            stages = {
                'Booked': 'Booking Confirmed',
                'Shooting': 'Shoot Completed',
                'Editing': 'Editing',
                'Album Ready': 'Album Designing / Printing / Ready for Delivery',
                'Delivered': 'Delivered'
            }
            current_stage = stages.get(booking.status, booking.status)
            expected_date = (booking.event_date + timedelta(days=14)).strftime('%d-%b-%Y')
            
            reply = (f"Order ID: **{formatted_id}**\n"
                     f"- **Current Stage**: {current_stage}\n"
                     f"- **Expected Delivery**: {expected_date}")
            return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}
        else:
            # If they just asked general tracking query without details:
            if "status" in cleaned or "album" in cleaned:
                reply = "Please provide your Order ID (e.g. CM1005) or the phone number registered during booking to track your status."
                return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 5. Check for Date Availability Inquiry
    # -------------------------------------------------------------------------
    extracted_dt = extract_date(message)
    if extracted_dt:
        existing_bookings = Booking.query.filter_by(event_date=extracted_dt).count()
        date_str = extracted_dt.strftime('%d-%b-%Y')
        if existing_bookings > 0:
            nearby = check_next_available_dates(extracted_dt)
            reply = f"Sorry, that date ({date_str}) is already booked. Here are nearby available dates: **{nearby}**."
        else:
            reply = f"Yes, the date **{date_str}** is available."
        return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 6. Photography Packages & Pricing
    # -------------------------------------------------------------------------
    price_keywords = ['price', 'pricing', 'rate', 'rates', 'cost', 'charge', 'charges', 'package', 'packages', 'evlo', 'yevlo', 'panam', 'kasu', 'kattanam', 'கட்டணம்', 'விலை', 'பேக்கேஜ்', 'செலவு']
    if any(kw in cleaned for kw in price_keywords) or any(cat.lower() in cleaned for cat in categoriesList):
        # Identify category
        matched_cat = None
        for cat in categoriesList:
            if cat.lower() in cleaned:
                matched_cat = cat
                break
                
        # Identify tier if any
        matched_tier = None
        for tier in ['Silver', 'Gold', 'Platinum']:
            if tier.lower() in cleaned:
                matched_tier = tier
                break
                
        if matched_cat:
            details = format_package_details(matched_cat, matched_tier)
            if details:
                return {'reply': f"{details}\nThank you for choosing our Photo Studio.", 'language': lang}
                
        # If no specific category matched, show general rates
        details = format_package_details('Wedding') # default show weddings
        reply = f"Here are our Wedding package details:\n\n{details}"
        return {'reply': f"{reply}\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 7. FAQs
    # -------------------------------------------------------------------------
    faq_matches = [
        # Advance payment
        (['advance', 'pay', 'முன்பணம்', 'அட்வான்ஸ்'], 
         "We require a 30% advance payment to secure your booking date. The remaining balance is payable after the shoot is completed."),
        # Delivery days
        (['delivery', 'deliver', 'days', 'eppo', 'எப்போது'], 
         "Standard digital photo delivery takes 3 to 5 days. Handcrafted photo albums are printed and delivered within 14 days of photo selection."),
        # Customization
        (['customize', 'custom', 'மாற்ற', 'கஸ்டமைஸ்'], 
         "Yes, you can fully customize any package. Our team will tailor the services to your event needs and budget limits."),
        # Travel outside city
        (['outside', 'travel', 'city', 'outstation', 'சென்னை', 'வெளியூர்'], 
         "Yes, we travel outside Chennai. Travel and accommodation charges are applicable depending on the event location."),
        # Select album photos
        (['select', 'choose', 'தேர்வு', 'செலக்ட்'], 
         "Yes, you can select your favorite photos for the album using our online customer selection dashboard."),
        # Add drone later
        (['add drone', 'drone later', 'ட்ரோன்'], 
         "Yes, you can add services like drone shoot, LED walls, or live streaming to your package at any stage before the shoot date."),
        # Offers
        (['offer', 'discount', 'discounts', 'தள்ளுபடி'], 
         "We currently offer a 10% discount on all pre-wedding shoots booked this month! Ask our team during your consultation.")
    ]
    
    for keywords, response in faq_matches:
        if any(kw in cleaned for kw in keywords):
            return {'reply': f"{response}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 8. Services, Portfolio & Studio Info
    # -------------------------------------------------------------------------
    if any(kw in cleaned for kw in ['service', 'services', 'photography', 'videography', 'drone', 'candid', 'traditional', 'led', 'stream', 'frame', 'reels', 'highlight', 'விளம்பரம்', 'சேவை']):
        reply = ("We offer comprehensive media services:\n"
                 "- **Photography & Videography**: Candid & Traditional coverage.\n"
                 "- **Special Tech**: 4K Drone shoot, LED walls, and live streaming.\n"
                 "- **Products**: Premium custom designed leather albums, digital highlights, and Reels.")
        return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    if any(kw in cleaned for kw in ['portfolio', 'gallery', 'works', 'photos', 'காட்சி']):
        reply = "You can browse our portfolio galleries: Wedding Gallery, Birthday Gallery, Baby Shoot Gallery, and Corporate Gallery on the catalogue page."
        return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # Location / Address details
    loc_keywords = ['location', 'address', 'place', 'where', 'map', 'office', 'studio', 'enga', 'iruku', 'address enna', 'yenga', 'முகவரி', 'இடம்', 'எங்கே', 'ஸ்டுடியோ']
    if any(kw in cleaned for kw in loc_keywords):
        reply = "Our studio name is **ClickMagic Photo Studio**.\nAddress: **45, Residency Road, Kumbakonam - 612001**.\nPhone: **+91 76049 79920**\nEmail: **info@clickmagicstudio.com**\nWorking Hours: **9:00 AM to 9:00 PM daily**."
        return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # Human support requests
    human_keywords = ['human', 'person', 'support', 'call me', 'talk to client', 'உதவி', 'பேச']
    if any(kw in cleaned for kw in human_keywords):
        reply = "I'll forward your enquiry to our studio team."
        return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 9. Greetings
    # -------------------------------------------------------------------------
    greet_keywords = ['hi', 'hello', 'helo', 'hey', 'vanakkam', 'வணக்கம்', 'ஹலோ', 'hola']
    if any(kw in cleaned for kw in greet_keywords) or not cleaned:
        reply = "Vanakkam & Hello! Welcome to ClickMagic Photo Studio. I am Studio AI Assistant. How can I help you today?"
        return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}

    # -------------------------------------------------------------------------
    # 10. Fallback / Out of scope
    # -------------------------------------------------------------------------
    reply = "I couldn't find that information. Our studio team will help you."
    return {'reply': f"{reply}\n\nThank you for choosing our Photo Studio.", 'language': lang}


