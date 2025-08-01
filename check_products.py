from app import app, db
from models import Product

with app.app_context():
    electronics = Product.query.filter_by(category='electronics').all()
    print(len(electronics))
    for product in electronics:
        print(product.name, product.image)
