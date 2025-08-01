from app import app, db
from models import Category

with app.app_context():
    db.session.query(Category).delete()  # Optional: clear existing categories
    db.session.commit()

    categories = [
        Category(name='Electronics', slug='electronics', image='electronics.png'),
        Category(name='Fashion', slug='fashion', image='fashion.png'),
        Category(name='Grocery', slug='grocery', image='grocery.png'),
        Category(name='Accessories', slug='accessories', image='accessories.png'),
        Category(name='Home Appliances', slug='home-appliances', image='home_appliances.png'),
    ]

    db.session.add_all(categories)
    db.session.commit()
    print("✅ Categories added.")
