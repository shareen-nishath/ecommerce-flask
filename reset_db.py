from app import app, db

with app.app_context():
    db.drop_all()        # ❌ Delete all existing tables
    db.create_all()      # ✅ Create new tables
    print("✅ Database reset complete!")
