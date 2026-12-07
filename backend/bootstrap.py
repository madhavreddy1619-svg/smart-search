"""Initialize a fresh demo database without deleting existing rows."""
from app.database import engine
from app.models.product_model import Base
from seed_products import seed_products
from seed_brand_products import seed_brand_products

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    seed_products()
    seed_brand_products()
