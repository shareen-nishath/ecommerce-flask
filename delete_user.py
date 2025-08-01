from models import db, User
from app import app

with app.app_context():
    user = User.query.filter_by(email="test@example.com").first()
    if user:
        db.session.delete(user)
        db.session.commit()
        print("🗑️ Old user deleted.")
    else:
        print("❌ User not found.")
