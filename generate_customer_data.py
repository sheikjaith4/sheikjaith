import random
from datetime import datetime, timedelta

def generate_sql():
    cities = [
        "Thanjavur", "Trichy", "Madurai", "Chennai", "Salem", 
        "Coimbatore", "Erode", "Tirunelveli", "Kumbakonam", "Thiruvarur", 
        "Nagapattinam", "Pudukkottai", "Karur", "Dindigul", "Villupuram"
    ]
    
    event_types = [
        "Wedding", "Engagement", "Reception", "Birthday", "Baby Shower",
        "Maternity", "Puberty Function", "House Warming", "Ear Piercing",
        "Corporate Event", "Temple Festival", "School Function"
    ]
    
    packages = ["Silver", "Gold", "Platinum", "Diamond"]
    
    statuses = [
        "Enquiry", "Confirmed", "Advance Paid", "Shoot Scheduled", 
        "Shoot Completed", "Editing", "Album Design", "Printing", 
        "Ready for Delivery", "Delivered"
    ]
    
    photographers = ["Arjun", "Karthik", "Vijay", "Rahul", "Praveen", "Siva"]
    
    album_types = ["Standard", "Premium", "Luxury"]
    
    yes_no = ["Yes", "No"]
    
    first_names_male = ["Arun", "Suresh", "Ramesh", "Karthik", "Vijay", "Ajith", "Dhanush", "Senthil", "Gopi", "Sanjay", "Muthu", "Raj", "Vignesh", "Prakash", "Manikandan"]
    first_names_female = ["Priya", "Sneha", "Anitha", "Sujatha", "Sunitha", "Kavitha", "Lakshmi", "Meena", "Divya", "Swathi", "Revathi", "Nithya", "Deepa", "Ramya"]
    last_names = ["Kumar", "Rajan", "Nadar", "Reddy", "Iyer", "Chettiar", "Pillai", "Thevar", "Gounder", "Naidu", "Swamy", "Krishnan", "Natarajan"]
    
    streets = ["Anna Nagar", "Gandhi Street", "Nehru Street", "Kamarajar Salai", "Cross Street", "Main Road", "Periyar Nagar", "TNHB Colony", "West Street", "East Street", "North Street", "South Street", "Netaji Road", "Housing Board"]

    def random_date(start, end):
        return start + timedelta(days=random.randint(0, (end - start).days))

    # To ensure uniqueness
    generated_mobiles = set()
    generated_emails = set()
    
    def get_unique_mobile():
        while True:
            # Indian mobiles start with 6-9
            num = str(random.randint(6000000000, 9999999999))
            if num not in generated_mobiles:
                generated_mobiles.add(num)
                return num

    def get_unique_email(fname, lname):
        base = f"{fname.lower()}{lname.lower()}"
        while True:
            num = random.randint(100, 9999)
            email = f"{base}{num}@gmail.com"
            if email not in generated_emails:
                generated_emails.add(email)
                return email

    sql = """
CREATE TABLE IF NOT EXISTS ai_photo_studio_customers (
    customer_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    age INT,
    mobile VARCHAR(15) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    city VARCHAR(100),
    event_type VARCHAR(100),
    event_date DATE,
    package VARCHAR(50),
    booking_amount DECIMAL(10,2),
    advance_paid DECIMAL(10,2),
    booking_status VARCHAR(50),
    photographer VARCHAR(50),
    album_type VARCHAR(50),
    video VARCHAR(10),
    drone_shoot VARCHAR(10),
    live_streaming VARCHAR(10),
    customer_address TEXT,
    created_date DATE,
    last_updated DATETIME
);

"""

    insert_statements = []
    
    start_date_event = datetime(2026, 1, 1)
    end_date_event = datetime(2027, 12, 31)
    
    start_date_created = datetime(2026, 1, 1)
    # Using a fixed "current date" for generation logic
    end_date_created = datetime(2026, 7, 24)

    for i in range(1, 251):
        cust_id = f"CUST{str(i).zfill(3)}"
        
        is_male = random.choice([True, False])
        if is_male:
            fname = random.choice(first_names_male)
        else:
            fname = random.choice(first_names_female)
            
        lname = random.choice(last_names)
        name = f"{fname} {lname}"
        
        age = random.randint(20, 60)
        mobile = get_unique_mobile()
        email = get_unique_email(fname, lname)
        
        city = random.choice(cities)
        street = random.choice(streets)
        door_no = random.randint(1, 999)
        pincode = random.randint(600000, 640000)
        address = f"{door_no}, {street}, {city} - {pincode}"
        
        event = random.choice(event_types)
        e_date = random_date(start_date_event, end_date_event).strftime("%Y-%m-%d")
        
        package = random.choice(packages)
        booking_amt = random.randint(15000, 250000)
        
        # Advance 20% to 50%
        adv_percent = random.uniform(0.20, 0.50)
        adv_amt = round(booking_amt * adv_percent)
        
        status = random.choice(statuses)
        photog = random.choice(photographers)
        album = random.choice(album_types)
        
        vid = random.choice(yes_no)
        drone = random.choice(yes_no)
        live = random.choice(yes_no)
        
        c_date_dt = random_date(start_date_created, end_date_created)
        c_date = c_date_dt.strftime("%Y-%m-%d")
        
        # Last updated is after created date
        l_update_dt = c_date_dt + timedelta(days=random.randint(0, 30), hours=random.randint(1, 23))
        l_update = l_update_dt.strftime("%Y-%m-%d %H:%M:%S")
        
        val = f"('{cust_id}', '{name}', {age}, '{mobile}', '{email}', '{city}', '{event}', '{e_date}', '{package}', {booking_amt}, {adv_amt}, '{status}', '{photog}', '{album}', '{vid}', '{drone}', '{live}', '{address}', '{c_date}', '{l_update}')"
        insert_statements.append(val)
        
    sql += "INSERT INTO ai_photo_studio_customers \n(customer_id, name, age, mobile, email, city, event_type, event_date, package, booking_amount, advance_paid, booking_status, photographer, album_type, video, drone_shoot, live_streaming, customer_address, created_date, last_updated)\nVALUES\n"
    
    sql += ",\n".join(insert_statements) + ";\n"
    
    with open('c:/Users/sheik/New folder (5)/photo_studio/ai_photo_studio_customers.sql', 'w') as f:
        f.write(sql)

generate_sql()
