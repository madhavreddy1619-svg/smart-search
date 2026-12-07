
from app.database import SessionLocal
from app.models.product_model import Product


PRODUCTS = [
    {
        "name": "HP LaserJet Printer",
        "category": "Printers",
        "price": 199.99
    },
    {
        "name": "HP OfficeJet Printer",
        "category": "Printers",
        "price": 149.99
    },
    {
        "name": "Logitech Wireless Mouse",
        "category": "Tech",
        "price": 24.99
    },
    {
        "name": "Dell 24 Inch Monitor",
        "category": "Monitors",
        "price": 149.99
    },
    {
        "name": "Canon Inkjet Printer",
        "category": "Printers",
        "price": 129.99
    },
    {
        "name": "Keurig Coffee Maker",
        "category": "Coffee & Tea",
        "price": 89.99
    }
]


def seed_brand_products():

    db = SessionLocal()
    added = 0

    try:

        for item in PRODUCTS:

            existing = (
                db.query(Product)
                .filter(Product.name == item["name"])
                .first()
            )

            if not existing:
                db.add(Product(**item))
                added += 1

        db.commit()

        print(f"{added} products added successfully.")

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":
    seed_brand_products()
