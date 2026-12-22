from app import app
from models import db, User

def initialize():
    with app.app_context():
        db.create_all()
        print("Database tables created successfully!")
        
        # Check if default admin exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@tms.local',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("Default admin created: (admin / admin123)")
        else:
            print("Admin user already exists.")

if __name__ == '__main__':
    initialize()