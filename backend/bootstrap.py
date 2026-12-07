"""Initialize a fresh demo database without deleting existing rows.

Runs at container start, and as the Vercel build step for the API service.
"""
import os
import sys

if __name__ == "__main__":
    if not os.getenv("DATABASE_URL"):
        print("DATABASE_URL is not set; skipping database setup.")
        sys.exit(0)

    from app.database import engine
    from app.models.product_model import Base
    import app.models.usage_model  # noqa: F401  (registers usage_counters)
    from seed_products import seed_products
    from seed_brand_products import seed_brand_products

    Base.metadata.create_all(bind=engine)
    seed_products()
    seed_brand_products()
    print("Database tables and demo catalog are ready.")
