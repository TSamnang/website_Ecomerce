from api import api_bp
from sqlalchemy import text
from extensions import db

@api_bp.route('/products')
def products():
    rows = [
        {
            "id": 1,
            "name": "Dell Inspiron 15 3520",
            "category": "Laptop",
            "price": 699,
            "stock": 15,
            "description": "15.6-inch laptop powered by Intel Core i5 processor with fast SSD storage for work and study.",
            "image": "/static/images/1.png"
        },
        {
            "id": 2,
            "name": "HP Pavilion 14",
            "category": "Laptop",
            "price": 749,
            "stock": 12,
            "description": "Compact 14-inch laptop featuring Intel Core i7 performance and sleek design.",
            "image": "/static/images/2.png"
        },
        {
            "id": 3,
            "name": "Lenovo IdeaPad Slim 3",
            "category": "Laptop",
            "price": 649,
            "stock": 18,
            "description": "Lightweight laptop with AMD Ryzen processor and long battery life.",
            "image": "/static/images/3.png"
        },
        {
            "id": 4,
            "name": "ASUS VivoBook 15",
            "category": "Laptop",
            "price": 799,
            "stock": 10,
            "description": "Modern laptop with vibrant display, fast SSD, and powerful multitasking capabilities.",
            "image": "/static/images/4.png"
        },
        {
            "id": 5,
            "name": "Acer Aspire 5",
            "category": "Laptop",
            "price": 729,
            "stock": 8,
            "description": "Reliable everyday laptop with Full HD screen and efficient performance.",
            "image": "/static/images/5.png"
        },
        {
            "id": 6,
            "name": "Samsung 24-inch Monitor",
            "category": "Monitor",
            "price": 149,
            "stock": 20,
            "description": "24-inch Full HD monitor ideal for office work and entertainment.",
            "image": "/static/images/6.png"
        },
        {
            "id": 7,
            "name": "LG UltraGear 27-inch",
            "category": "Monitor",
            "price": 299,
            "stock": 7,
            "description": "Gaming monitor with high refresh rate and immersive visuals.",
            "image": "/static/images/7.png"
        },
        {
            "id": 8,
            "name": "Dell 32-inch Curved Monitor",
            "category": "Monitor",
            "price": 399,
            "stock": 5,
            "description": "Large curved display designed for productivity and entertainment.",
            "image": "/static/images/8.png"
        },
        {
            "id": 9,
            "name": "WD Blue 1TB SSD",
            "category": "Storage",
            "price": 89,
            "stock": 25,
            "description": "Fast and reliable 1TB solid-state drive for everyday computing.",
            "image": "/static/images/9.png"
        },
        {
            "id": 10,
            "name": "Samsung 980 Pro 1TB SSD",
            "category": "Storage",
            "price": 129,
            "stock": 20,
            "description": "High-performance NVMe SSD with exceptional read and write speeds.",
            "image": "/static/images/10.png"
        },
        {
            "id": 11,
            "name": "Seagate Barracuda 2TB HDD",
            "category": "Storage",
            "price": 69,
            "stock": 30,
            "description": "Affordable 2TB hard drive for mass storage and backups.",
            "image": "/static/images/11.png"
        },
        {
            "id": 12,
            "name": "Corsair Vengeance 16GB DDR4",
            "category": "RAM",
            "price": 79,
            "stock": 22,
            "description": "High-quality DDR4 memory designed for gaming and productivity.",
            "image": "/static/images/12.png"
        },
        {
            "id": 13,
            "name": "Kingston Fury 32GB DDR5",
            "category": "RAM",
            "price": 149,
            "stock": 14,
            "description": "Premium DDR5 memory delivering next-generation performance.",
            "image": "/static/images/13.png"
        },
        {
            "id": 14,
            "name": "Logitech G102 Gaming Mouse",
            "category": "Mouse",
            "price": 25,
            "stock": 40,
            "description": "Affordable gaming mouse with RGB lighting and precise tracking.",
            "image": "/static/images/14.png"
        },
        {
            "id": 15,
            "name": "Razer DeathAdder Essential",
            "category": "Mouse",
            "price": 39,
            "stock": 25,
            "description": "Ergonomic gaming mouse with accurate optical sensor.",
            "image": "/static/images/15.png"
        },
        {
            "id": 16,
            "name": "Logitech K380 Keyboard",
            "category": "Keyboard",
            "price": 45,
            "stock": 18,
            "description": "Compact wireless keyboard compatible with multiple devices.",
            "image": "/static/images/16.png"
        },
        {
            "id": 17,
            "name": "Redragon K552 Keyboard",
            "category": "Keyboard",
            "price": 59,
            "stock": 16,
            "description": "Mechanical gaming keyboard with durable switches and RGB effects.",
            "image": "/static/images/17.png"
        },
        {
            "id": 18,
            "name": "TP-Link Archer C6 Router",
            "category": "Networking",
            "price": 55,
            "stock": 12,
            "description": "Dual-band Wi-Fi router providing stable and fast internet connectivity.",
            "image": "/static/images/18.png"
        },
        {
            "id": 19,
            "name": "Canon PIXMA G3010 Printer",
            "category": "Printer",
            "price": 189,
            "stock": 6,
            "description": "All-in-one ink tank printer with wireless printing support.",
            "image": "/static/images/19.png"
        },
        {
            "id": 20,
            "name": "Epson EcoTank L3250 Printer",
            "category": "Printer",
            "price": 229,
            "stock": 8,
            "description": "EcoTank printer with ultra-low-cost printing and Wi-Fi connectivity.",
            "image": "/static/images/20.png"
        }
    ]
    return rows