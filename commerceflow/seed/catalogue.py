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

COURIERS = ["City courier", "Express courier", "Own rider"]
# payment method -> relative share of orders
PAYMENT_METHODS = {"cash": 48, "mobile_wallet": 36, "card": 12, "bank_transfer": 4}

# name, channel, first day and last day counted from today, stage, share of the budget spent
ACTIVATIONS = [
    ("Eid collection on Facebook", "facebook", -78, -64, "done", "0.96"),
    ("Monsoon home sale", "website", -52, -45, "done", "1.08"),
    ("Handloom stories", "instagram", -30, -9, "done", "0.88"),
    ("Winter street fair", "event", -6, 5, "running", "0.55"),
    ("Boutique visits", "phone", -3, 14, "running", "0.20"),
    ("New year gift boxes", "whatsapp", 6, 13, "planned", "0"),
]

# channel, who wrote, then their messages and our replies in turn
CONVERSATIONS = [
    ("instagram", "Mitu K.", ["Is the handloom saree available in blue?"]),
    ("facebook", "Rakib H.", ["Do you deliver to Rangpur?", "Yes, in two to four days.", "Great"]),
    ("whatsapp", "Cafe Shapla", ["We need 40 clay tea sets. What is your best price?"]),
    ("instagram", "Sadia R.", ["The panjabi is lovely! Do you have size XL?"]),
    ("facebook", "Tanvir A.", ["My parcel has not arrived yet.", "Sorry! I will ask the courier."]),
    ("whatsapp", "Green Hotel", ["Please send a price list for bedsheets."]),
    ("instagram", "Nusrat J.", ["Thank you, the scarf is perfect.", "Happy to hear that!"]),
]

LEAD_TITLES = [
    "Eid gift boxes for an office",
    "Uniform order for a school",
    "Wholesale sarees for a boutique",
    "Tea sets for a cafe",
    "Corporate tote bags",
    "Hotel bedsheet supply",
]
TASK_TITLES = ["Call back about delivery", "Send a price quote", "Confirm size and colour"]
