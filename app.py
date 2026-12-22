from flask import Flask, render_template, redirect, url_for, flash, request, abort, Response
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy import or_, func
from datetime import datetime, timedelta
import pandas as pd
import io
import csv
from config import Config
from models import db, User, Tender, Bookmark, AIAnalysis
from services.ai_service import analyze_tender_content

app = Flask(__name__)
app.config.from_object(Config)

# Initialize Database
db.init_app(app)

# Initialize Login Manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ==================== AUTH ROUTES ====================

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if not user.is_active:
                flash('Account deactivated. Contact system administrator.', 'danger')
                return render_template('login.html')
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

# ==================== DASHBOARD ====================

@app.route('/dashboard')
@login_required
def dashboard():
    total = Tender.query.count()
    active = Tender.query.filter(Tender.status.in_(['New', 'Under Review', 'Shortlisted', 'Applied'])).count()
    closed = Tender.query.filter_by(status='Closed').count()
    bookmarked = Bookmark.query.filter_by(user_id=current_user.id).count()

    status_counts = db.session.query(
        Tender.status, func.count(Tender.id)
    ).group_by(Tender.status).all()
    status_labels = [s[0] for s in status_counts]
    status_data = [s[1] for s in status_counts]

    dept_counts = db.session.query(
        Tender.department, func.count(Tender.id)
    ).group_by(Tender.department).order_by(func.count(Tender.id).desc()).limit(6).all()
    dept_labels = [d[0] for d in dept_counts]
    dept_data = [d[1] for d in dept_counts]

    cat_counts = db.session.query(
        Tender.category, func.count(Tender.id)
    ).group_by(Tender.category).order_by(func.count(Tender.id).desc()).limit(6).all()
    cat_labels = [c[0] for c in cat_counts]
    cat_data = [c[1] for c in cat_counts]

    today = datetime.now().date()
    deadline_limit = today + timedelta(days=30)
    upcoming = Tender.query.filter(
        Tender.closing_date >= today,
        Tender.closing_date <= deadline_limit,
        Tender.status != 'Closed'
    ).order_by(Tender.closing_date.asc()).limit(5).all()

    recent = Tender.query.order_by(Tender.created_at.desc()).limit(5).all()

    return render_template('dashboard.html',
                           total=total, active=active,
                           closed=closed, bookmarked=bookmarked,
                           status_labels=status_labels, status_data=status_data,
                           dept_labels=dept_labels, dept_data=dept_data,
                           cat_labels=cat_labels, cat_data=cat_data,
                           upcoming=upcoming, recent=recent)

# ==================== TENDER CRUD ====================

@app.route('/tenders')
@login_required
def tenders():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    dept = request.args.get('department', '').strip()
    cat = request.args.get('category', '').strip()
    status = request.args.get('status', '').strip()
    location = request.args.get('location', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()

    query = Tender.query

    if search:
        search_filter = f'%{search}%'
        query = query.filter(
            or_(
                Tender.reference_number.ilike(search_filter),
                Tender.title.ilike(search_filter),
                Tender.description.ilike(search_filter),
                Tender.department.ilike(search_filter),
                Tender.category.ilike(search_filter),
                Tender.location.ilike(search_filter),
                Tender.organization.ilike(search_filter),
                Tender.keywords.ilike(search_filter)
            )
        )

    if dept:
        query = query.filter(Tender.department == dept)
    if cat:
        query = query.filter(Tender.category == cat)
    if status:
        query = query.filter(Tender.status == status)
    if location:
        query = query.filter(Tender.location == location)
    if date_from:
        try:
            query = query.filter(Tender.closing_date >= datetime.strptime(date_from, '%Y-%m-%d').date())
        except ValueError:
            pass
    if date_to:
        try:
            query = query.filter(Tender.closing_date <= datetime.strptime(date_to, '%Y-%m-%d').date())
        except ValueError:
            pass

    tenders_list = query.order_by(Tender.created_at.desc()).paginate(page=page, per_page=10)

    departments = db.session.query(Tender.department).distinct().order_by(Tender.department).all()
    categories = db.session.query(Tender.category).distinct().order_by(Tender.category).all()
    locations = db.session.query(Tender.location).distinct().order_by(Tender.location).all()

    return render_template('tenders.html',
                           tenders=tenders_list,
                           search=search,
                           dept=dept, cat=cat, status=status,
                           location=location,
                           date_from=date_from, date_to=date_to,
                           departments=[d[0] for d in departments],
                           categories=[c[0] for c in categories],
                           locations=[l[0] for l in locations if l[0]])


@app.route('/tender/add', methods=['GET', 'POST'])
@login_required
def add_tender():
    if request.method == 'POST':
        try:
            pub_date = request.form.get('publishing_date')
            close_date = request.form.get('closing_date')
            tender = Tender(
                reference_number=request.form['reference_number'].strip(),
                title=request.form['title'].strip(),
                description=request.form.get('description', '').strip(),
                department=request.form['department'].strip(),
                category=request.form['category'].strip(),
                organization=request.form.get('organization', '').strip(),
                location=request.form.get('location', '').strip(),
                tender_value=float(request.form['tender_value']) if request.form.get('tender_value') else None,
                publishing_date=datetime.strptime(pub_date, '%Y-%m-%d').date() if pub_date else None,
                closing_date=datetime.strptime(close_date, '%Y-%m-%d').date() if close_date else None,
                status=request.form.get('status', 'New'),
                source=request.form.get('source', '').strip(),
                document_url=request.form.get('document_url', '').strip(),
                keywords=request.form.get('keywords', '').strip(),
                created_by=current_user.id
            )
            db.session.add(tender)
            db.session.commit()
            flash('Tender added successfully!', 'success')
            return redirect(url_for('tenders'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding tender: {str(e)}', 'danger')
    return render_template('tender_form.html', tender=None, action='Add')

@app.route('/tender/<int:tender_id>')
@login_required
def tender_detail(tender_id):
    tender = db.session.get(Tender, tender_id) or abort(404)
    is_bookmarked = Bookmark.query.filter_by(user_id=current_user.id, tender_id=tender.id).first() is not None
    latest_analysis = AIAnalysis.query.filter_by(tender_id=tender.id).order_by(AIAnalysis.created_at.desc()).first()
    return render_template('tender_detail.html', tender=tender, is_bookmarked=is_bookmarked, analysis=latest_analysis)

@app.route('/tender/<int:tender_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_tender(tender_id):
    tender = db.session.get(Tender, tender_id) or abort(404)
    if request.method == 'POST':
        try:
            pub_date = request.form.get('publishing_date')
            close_date = request.form.get('closing_date')
            tender.reference_number = request.form['reference_number'].strip()
            tender.title = request.form['title'].strip()
            tender.description = request.form.get('description', '').strip()
            tender.department = request.form['department'].strip()
            tender.category = request.form['category'].strip()
            tender.organization = request.form.get('organization', '').strip()
            tender.location = request.form.get('location', '').strip()
            tender.tender_value = float(request.form['tender_value']) if request.form.get('tender_value') else None
            tender.publishing_date = datetime.strptime(pub_date, '%Y-%m-%d').date() if pub_date else None
            tender.closing_date = datetime.strptime(close_date, '%Y-%m-%d').date() if close_date else None
            tender.status = request.form.get('status', tender.status)
            tender.source = request.form.get('source', '').strip()
            tender.document_url = request.form.get('document_url', '').strip()
            tender.keywords = request.form.get('keywords', '').strip()
            db.session.commit()
            flash('Tender updated successfully!', 'success')
            return redirect(url_for('tender_detail', tender_id=tender.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating tender: {str(e)}', 'danger')
    return render_template('tender_form.html', tender=tender, action='Edit')

@app.route('/tender/<int:tender_id>/delete', methods=['POST'])
@login_required
def delete_tender(tender_id):
    tender = db.session.get(Tender, tender_id) or abort(404)
    if current_user.role != 'admin' and tender.created_by != current_user.id:
        flash('You do not have permission to delete this tender.', 'danger')
        return redirect(url_for('tender_detail', tender_id=tender.id))
    try:
        db.session.delete(tender)
        db.session.commit()
        flash('Tender deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting tender: {str(e)}', 'danger')
    return redirect(url_for('tenders'))

# ==================== STATUS, BOOKMARKS & AI ROUTES ====================

@app.route('/tender/<int:tender_id>/status', methods=['POST'])
@login_required
def update_status(tender_id):
    tender = db.session.get(Tender, tender_id) or abort(404)
    new_status = request.form.get('status')
    
    valid_statuses = ['New', 'Under Review', 'Shortlisted', 'Applied', 'Rejected', 'Closed']
    if new_status in valid_statuses:
        tender.status = new_status
        db.session.commit()
        flash(f'Tender status successfully updated to "{new_status}".', 'success')
    else:
        flash('Invalid status provided.', 'danger')
        
    return redirect(url_for('tender_detail', tender_id=tender.id))

@app.route('/tender/<int:tender_id>/bookmark', methods=['POST'])
@login_required
def toggle_bookmark(tender_id):
    tender = db.session.get(Tender, tender_id) or abort(404)
    bookmark = Bookmark.query.filter_by(user_id=current_user.id, tender_id=tender.id).first()

    if bookmark:
        db.session.delete(bookmark)
        db.session.commit()
        flash('Tender removed from bookmarks.', 'info')
    else:
        bookmark = Bookmark(user_id=current_user.id, tender_id=tender.id)
        db.session.add(bookmark)
        db.session.commit()
        flash('Tender successfully bookmarked!', 'success')

    return redirect(request.referrer or url_for('tender_detail', tender_id=tender.id))

@app.route('/bookmarks')
@login_required
def bookmarks():
    page = request.args.get('page', 1, type=int)
    bookmarks_list = Tender.query.join(Bookmark).filter(Bookmark.user_id == current_user.id).order_by(Bookmark.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('bookmarks.html', tenders=bookmarks_list)

@app.route('/tender/<int:tender_id>/analyze', methods=['POST'])
@login_required
def analyze_tender(tender_id):
    tender = db.session.get(Tender, tender_id) or abort(404)
    result = analyze_tender_content(tender)
    
    analysis = AIAnalysis(
        tender_id=tender.id,
        user_id=current_user.id,
        analysis_text=result['analysis_text'],
        relevance_score=result['relevance_score']
    )
    db.session.add(analysis)
    db.session.commit()
    
    flash(f"AI Tender Intelligence Report generated ({result['mode']})!", 'success')
    return redirect(url_for('tender_detail', tender_id=tender.id))

# ==================== REPORTS ROUTE ====================

@app.route('/reports')
@login_required
def reports():
    total_count = Tender.query.count()
    active_count = Tender.query.filter(Tender.status.in_(['New', 'Under Review', 'Shortlisted', 'Applied'])).count()
    
    total_valuation = db.session.query(func.sum(Tender.tender_value)).scalar() or 0.0
    avg_valuation = db.session.query(func.avg(Tender.tender_value)).scalar() or 0.0
    analyzed_count = db.session.query(func.count(func.distinct(AIAnalysis.tender_id))).scalar() or 0

    dept_stats = db.session.query(
        Tender.department,
        func.count(Tender.id).label('tender_count'),
        func.coalesce(func.sum(Tender.tender_value), 0).label('total_val')
    ).group_by(Tender.department).order_by(func.count(Tender.id).desc()).all()

    cat_stats = db.session.query(
        Tender.category,
        func.count(Tender.id).label('tender_count'),
        func.coalesce(func.sum(Tender.tender_value), 0).label('total_val')
    ).group_by(Tender.category).order_by(func.count(Tender.id).desc()).all()

    status_stats = db.session.query(
        Tender.status,
        func.count(Tender.id).label('tender_count')
    ).group_by(Tender.status).all()

    high_value_tenders = Tender.query.filter(Tender.tender_value.isnot(None))\
                                     .order_by(Tender.tender_value.desc())\
                                     .limit(5).all()

    return render_template(
        'reports.html',
        total_count=total_count,
        active_count=active_count,
        total_valuation=total_valuation,
        avg_valuation=avg_valuation,
        analyzed_count=analyzed_count,
        dept_stats=dept_stats,
        cat_stats=cat_stats,
        status_stats=status_stats,
        high_value_tenders=high_value_tenders
    )

# ==================== ADMIN USER MANAGEMENT ROUTES ====================

@app.route('/users')
@login_required
def users():
    if current_user.role != 'admin':
        flash('Access restricted to Administrators.', 'danger')
        return redirect(url_for('dashboard'))
    
    user_list = User.query.order_by(User.created_at.desc()).all()
    return render_template('users.html', users=user_list)

@app.route('/users/add', methods=['POST'])
@login_required
def add_user():
    if current_user.role != 'admin':
        flash('Access restricted to Administrators.', 'danger')
        return redirect(url_for('dashboard'))

    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '')
    role = request.form.get('role', 'user')

    if not username or not email or not password:
        flash('All fields are required.', 'danger')
        return redirect(url_for('users'))

    if User.query.filter_by(username=username).first():
        flash('Username already exists. Please choose a different username.', 'warning')
        return redirect(url_for('users'))

    if User.query.filter_by(email=email).first():
        flash('Email address is already registered.', 'warning')
        return redirect(url_for('users'))

    new_user = User(username=username, email=email, role=role)
    new_user.set_password(password)
    
    db.session.add(new_user)
    db.session.commit()
    flash(f'Account for "{username}" created successfully with {role.upper()} privileges!', 'success')
    return redirect(url_for('users'))

@app.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@login_required
def toggle_user_status(user_id):
    if current_user.role != 'admin':
        flash('Access restricted to Administrators.', 'danger')
        return redirect(url_for('dashboard'))

    if user_id == current_user.id:
        flash('Action Denied: You cannot deactivate your own active administrative account.', 'warning')
        return redirect(url_for('users'))

    user = db.session.get(User, user_id) or abort(404)
    user.is_active = not user.is_active
    db.session.commit()
    
    state = "activated" if user.is_active else "deactivated"
    flash(f'User account "{user.username}" has been {state}.', 'info')
    return redirect(url_for('users'))

@app.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
        flash('Access restricted to Administrators.', 'danger')
        return redirect(url_for('dashboard'))

    if user_id == current_user.id:
        flash('Action Denied: You cannot delete your own administrative account.', 'warning')
        return redirect(url_for('users'))

    user = db.session.get(User, user_id) or abort(404)
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    flash(f'User account "{username}" has been permanently deleted.', 'success')
    return redirect(url_for('users'))

# ==================== CSV IMPORT / EXPORT ROUTES ====================

@app.route('/import-csv', methods=['GET', 'POST'])
@login_required
def import_csv():
    if current_user.role != 'admin':
        flash('Access restricted to Administrators.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        if 'csv_file' not in request.files:
            flash('No file detected.', 'warning')
            return redirect(request.url)
        
        file = request.files['csv_file']
        if file.filename == '':
            flash('No file selected.', 'warning')
            return redirect(request.url)

        if file and file.filename.endswith('.csv'):
            try:
                stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
                df = pd.read_csv(stream)
                
                required_cols = ['reference_number', 'title', 'department', 'category']
                missing_cols = [col for col in required_cols if col not in df.columns]
                
                if missing_cols:
                    flash(f'Malformed CSV. Missing columns: {", ".join(missing_cols)}', 'danger')
                    return render_template('import_csv.html')

                success_count = 0
                duplicate_count = 0
                error_count = 0

                for index, row in df.iterrows():
                    ref_no = str(row['reference_number']).strip()
                    
                    if Tender.query.filter_by(reference_number=ref_no).first():
                        duplicate_count += 1
                        continue

                    try:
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
                            created_by=current_user.id
                        )
                        db.session.add(tender)
                        success_count += 1
                    except Exception:
                        error_count += 1

                db.session.commit()
                flash(f'CSV Processed! Imported: {success_count}, Skipped Duplicates: {duplicate_count}, Failed: {error_count}', 'success')
                return redirect(url_for('tenders'))
                
            except Exception as e:
                db.session.rollback()
                flash(f'Error reading CSV: {str(e)}', 'danger')
        else:
            flash('Please upload a plain-text .csv file only.', 'danger')
            
    return render_template('import_csv.html')

@app.route('/export-csv')
@login_required
def export_csv():
    search = request.args.get('search', '').strip()
    dept = request.args.get('department', '').strip()
    cat = request.args.get('category', '').strip()
    status = request.args.get('status', '').strip()
    location = request.args.get('location', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()

    query = Tender.query

    if search:
        search_filter = f'%{search}%'
        query = query.filter(
            or_(
                Tender.reference_number.ilike(search_filter),
                Tender.title.ilike(search_filter),
                Tender.description.ilike(search_filter),
                Tender.department.ilike(search_filter),
                Tender.category.ilike(search_filter),
                Tender.location.ilike(search_filter),
                Tender.organization.ilike(search_filter),
                Tender.keywords.ilike(search_filter)
            )
        )

    if dept:
        query = query.filter(Tender.department == dept)
    if cat:
        query = query.filter(Tender.category == cat)
    if status:
        query = query.filter(Tender.status == status)
    if location:
        query = query.filter(Tender.location == location)
    if date_from:
        try:
            query = query.filter(Tender.closing_date >= datetime.strptime(date_from, '%Y-%m-%d').date())
        except ValueError:
            pass
    if date_to:
        try:
            query = query.filter(Tender.closing_date <= datetime.strptime(date_to, '%Y-%m-%d').date())
        except ValueError:
            pass

    export_list = query.order_by(Tender.created_at.desc()).all()

    def generate():
        data = io.StringIO()
        writer = csv.writer(data)
        writer.writerow([
            'Reference Number', 'Title', 'Description', 'Department', 'Category', 
            'Organization', 'Location', 'Tender Value', 'Publishing Date', 
            'Closing Date', 'Status', 'Source', 'Document URL', 'Keywords'
        ])
        yield data.getvalue()
        data.seek(0)
        data.truncate(0)

        for t in export_list:
            writer.writerow([
                t.reference_number,
                t.title,
                t.description or '',
                t.department,
                t.category,
                t.organization or '',
                t.location or '',
                t.tender_value or '',
                t.publishing_date.strftime('%Y-%m-%d') if t.publishing_date else '',
                t.closing_date.strftime('%Y-%m-%d') if t.closing_date else '',
                t.status,
                t.source or '',
                t.document_url or '',
                t.keywords or ''
            ])
            yield data.getvalue()
            data.seek(0)
            data.truncate(0)

    response = Response(generate(), mimetype='text/csv')
    response.headers.set("Content-Disposition", "attachment", filename=f"Tenders_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    return response

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)