"""Fixed lists that the generator draws from."""

from decimal import Decimal

from commerceflow.domains.products.schemas import ProductInput

# name, category, price in BDT
_PRODUCTS = [
    ("Cotton panjabi", "Clothing", 1450),
    ("Handloom saree", "Clothing", 3200),
    ("Kids t-shirt", "Clothing", 380),
    ("Denim jacket", "Clothing", 2100),
    ("Leather sandals", "Footwear", 1250),
    ("Canvas sneakers", "Footwear", 1850),
    ("Jute tote bag", "Accessories", 450),
    ("Leather wallet", "Accessories", 780),
    ("Knitted scarf", "Accessories", 520),
    ("Clay tea set", "Home", 980),
    ("Nakshi cushion cover", "Home", 640),
    ("Bamboo lamp", "Home", 1700),
    ("Cotton bedsheet", "Home", 1550),
    ("Mustard oil 1 L", "Grocery", 320),
    ("Black tea 400 g", "Grocery", 260),
    ("Sundarban honey 500 g", "Grocery", 690),
]

PRODUCTS = [
    ProductInput(sku=f"SKU-{number:03}", name=name, category=category, unit_price=Decimal(price))
    for number, (name, category, price) in enumerate(_PRODUCTS, start=1)
]

FIRST_NAMES = ["Arif", "Nusrat", "Tanvir", "Farhana", "Rakib", "Sadia", "Imran", "Mitu", "Sabbir"]
LAST_NAMES = ["Hossain", "Akter", "Rahman", "Islam", "Chowdhury", "Khan", "Sarker", "Das"]

DISTRICTS = ["Dhaka", "Chattogram", "Sylhet", "Khulna", "Rajshahi", "Gazipur", "Cumilla"]

# channel -> relative share of orders
CHANNELS = {"website": 34, "facebook": 27, "instagram": 13, "whatsapp": 14, "marketplace": 12}

LEAD_TITLES = [
    "Eid gift boxes for an office",
    "Uniform order for a school",
    "Wholesale sarees for a boutique",
    "Tea sets for a cafe",
    "Corporate tote bags",
    "Hotel bedsheet supply",
]
TASK_TITLES = ["Call back about delivery", "Send a price quote", "Confirm size and colour"]
