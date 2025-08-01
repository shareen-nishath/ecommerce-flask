from app import app, db
from models import User  # Adjust the import path if your model is elsewhere

with app.app_context():
    admin_user = User(
        username='admin',
        email='admin@example.com',
        is_admin=True
    )
    admin_user.set_password('admin123')  # ✅ Hash the password using your model's method

    db.session.add(admin_user)
    db.session.commit()

    print("✅ Admin user created!")
