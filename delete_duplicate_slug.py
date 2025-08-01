from app import app, db
from models import Category

with app.app_context():
    Category.query.filter_by(slug='books').delete()
    db.session.commit()
    print("Deleted duplicate category with slug 'books'")
