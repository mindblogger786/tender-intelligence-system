import os
import pandas as pd
from app import app
from models import db, User, Tender, Bookmark, AIAnalysis
from services.ai_service import analyze_tender_content

def seed_database():
    with app.app_context():
        print("--- Initializing Database Seeding ---")
        
        # 1. Create tables if they do not exist
        db.create_all()

        # 2. Seed Default Admin User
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
            print("[+] Created Admin Account: admin / admin123")
        else:
            print("[*] Admin Account already exists.")

        # 3. Seed Default Standard User
        analyst = User.query.filter_by(username='analyst1').first()
        if not analyst:
            analyst = User(
                username='analyst1',
                email='analyst1@tms.local',
                role='user'
            )
            analyst.set_password('user123')
            db.session.add(analyst)
            db.session.commit()
            print("[+] Created Standard User Account: analyst1 / user123")
        else:
            print("[*] Standard User Account already exists.")

        # 4. Seed Sample Tenders from CSV if table is empty or sparsely populated
        csv_path = 'sample_tenders.csv'
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            added_count = 0
            for _, row in df.iterrows():
                ref_no = str(row['reference_number']).strip()
                if not Tender.query.filter_by(reference_number=ref_no).first():
                    pub_date_val = pd.to_datetime(row['publishing_date']).date() if 'publishing_date' in row and pd.notna(row['publishing_date']) else None
                    close_date_val = pd.to_datetime(row['closing_date']).date() if 'closing_date' in row and pd.notna(row['closing_date']) else None
                    tender_val = float(row['tender_value']) if 'tender_value' in row and pd.notna(row['tender_value']) else None

                    tender = Tender(
                        reference_number=ref_no,
                        title=str(row['title']).strip(),
                        description=str(row['description']).strip() if 'description' in row and pd.notna(row['description']) else None,
                        department=str(row['department']).strip(),
                        category=str(row['category']).strip(),
                        organization=str(row['organization']).strip() if 'organization' in row and pd.notna(row['organization']) else None,
                        location=str(row['location']).strip() if 'location' in row and pd.notna(row['location']) else None,
                        tender_value=tender_val,
                        publishing_date=pub_date_val,
                        closing_date=close_date_val,
                        status=str(row['status']).strip() if 'status' in row and pd.notna(row['status']) else 'New',
                        source=str(row['source']).strip() if 'source' in row and pd.notna(row['source']) else None,
                        document_url=str(row['document_url']).strip() if 'document_url' in row and pd.notna(row['document_url']) else None,
                        keywords=str(row['keywords']).strip() if 'keywords' in row and pd.notna(row['keywords']) else None,
                        created_by=admin.id
                    )
                    db.session.add(tender)
                    added_count += 1
            
            db.session.commit()
            print(f"[+] Imported {added_count} sample tender records from CSV.")
        else:
            print("[!] sample_tenders.csv not found in root directory.")

        # 5. Seed a Sample Bookmark and AI Analysis for demonstration
        sample_tender = Tender.query.first()
        if sample_tender:
            # Seed bookmark for admin
            if not Bookmark.query.filter_by(user_id=admin.id, tender_id=sample_tender.id).first():
                bm = Bookmark(user_id=admin.id, tender_id=sample_tender.id)
                db.session.add(bm)
                db.session.commit()
                print(f"[+] Bookmarked tender '{sample_tender.reference_number}' for admin.")

            # Seed AI Analysis for sample tender
            if not AIAnalysis.query.filter_by(tender_id=sample_tender.id).first():
                result = analyze_tender_content(sample_tender)
                analysis = AIAnalysis(
                    tender_id=sample_tender.id,
                    user_id=admin.id,
                    analysis_text=result['analysis_text'],
                    relevance_score=result['relevance_score']
                )
                db.session.add(analysis)
                db.session.commit()
                print(f"[+] Generated pre-cached AI Analysis for '{sample_tender.reference_number}'.")

        print("--- Database Seeding Complete & Verified ---")

if __name__ == '__main__':
    seed_database()