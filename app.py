from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///job_portal.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'replace-with-secure-key'

app.jinja_env.globals['datetime'] = datetime

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='job_seeker')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    company = db.Column(db.String(120), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    salary = db.Column(db.String(80), nullable=True)
    category = db.Column(db.String(120), nullable=True)
    posted_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    applicant_name = db.Column(db.String(120), nullable=False)
    applicant_email = db.Column(db.String(120), nullable=False)
    resume = db.Column(db.Text, nullable=True)
    cover_letter = db.Column(db.Text, nullable=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@app.before_first_request
def create_tables():
    db.create_all()
    if not User.query.filter_by(email='admin@jobportal.com').first():
        admin = User(name='Admin', email='admin@jobportal.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()

@app.before_request
def load_logged_in_user():
    user_id = session.get('user_id')
    if user_id:
        g.user = User.query.get(user_id)
    else:
        g.user = None

def login_required(role=None):
    def wrapper(view):
        def wrapped_view(**kwargs):
            if g.user is None:
                return redirect(url_for('login'))
            if role and g.user.role != role and g.user.role != 'admin':
                flash('You do not have access to that page.', 'warning')
                return redirect(url_for('dashboard'))
            return view(**kwargs)
        wrapped_view.__name__ = view.__name__
        return wrapped_view
    return wrapper

@app.route('/')
def home():
    search = request.args.get('search', '').strip()
    location = request.args.get('location', '').strip()
    category = request.args.get('category', '').strip()
    company = request.args.get('company', '').strip()

    jobs = Job.query.order_by(Job.created_at.desc())
    if search:
        jobs = jobs.filter(Job.title.ilike(f'%{search}%') | Job.description.ilike(f'%{search}%'))
    if location:
        jobs = jobs.filter(Job.location.ilike(f'%{location}%'))
    if category:
        jobs = jobs.filter(Job.category.ilike(f'%{category}%'))
    if company:
        jobs = jobs.filter(Job.company.ilike(f'%{company}%'))
    jobs = jobs.all()

    categories = [row.category for row in Job.query.with_entities(Job.category).distinct().all() if row.category]
    locations = [row.location for row in Job.query.with_entities(Job.location).distinct().all()]
    companies = [row.company for row in Job.query.with_entities(Job.company).distinct().all()]

    return render_template('home.html', jobs=jobs, categories=categories, locations=locations, companies=companies)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        role = request.form.get('role', 'job_seeker')

        if not name or not email or not password:
            flash('Please fill out all required fields.', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
        else:
            user = User(name=name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Registration successful. Please log in.', 'success')
            return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            session.clear()
            session['user_id'] = user.id
            flash('Logged in successfully.', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    if g.user is None:
        return redirect(url_for('login'))

    if g.user.role == 'employer':
        jobs = Job.query.filter_by(posted_by=g.user.id).order_by(Job.created_at.desc()).all()
        return render_template('dashboard.html', jobs=jobs)
    elif g.user.role == 'job_seeker':
        applications = Application.query.filter_by(applicant_email=g.user.email).order_by(Application.created_at.desc()).all()
        return render_template('dashboard.html', applications=applications)
    elif g.user.role == 'admin':
        users = User.query.order_by(User.created_at.desc()).all()
        jobs = Job.query.order_by(Job.created_at.desc()).all()
        return render_template('admin_dashboard.html', users=users, jobs=jobs)

@app.route('/post-job', methods=['GET', 'POST'])
@login_required(role='employer')
def post_job():
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form['description'].strip()
        company = request.form['company'].strip()
        location = request.form['location'].strip()
        salary = request.form['salary'].strip()
        category = request.form['category'].strip()

        if not title or not description or not company or not location:
            flash('Please provide all required job details.', 'danger')
        else:
            job = Job(
                title=title,
                description=description,
                company=company,
                location=location,
                salary=salary,
                category=category,
                posted_by=g.user.id
            )
            db.session.add(job)
            db.session.commit()
            flash('Job posted successfully.', 'success')
            return redirect(url_for('dashboard'))

    return render_template('post_job.html')

@app.route('/jobs/<int:job_id>')
def job_detail(job_id):
    job = Job.query.get_or_404(job_id)
    return render_template('job_detail.html', job=job)

@app.route('/jobs/<int:job_id>/apply', methods=['GET', 'POST'])
@login_required(role='job_seeker')
def apply_job(job_id):
    job = Job.query.get_or_404(job_id)
    if request.method == 'POST':
        resume = request.form['resume'].strip()
        cover_letter = request.form['cover_letter'].strip()

        application = Application(
            applicant_name=g.user.name,
            applicant_email=g.user.email,
            resume=resume,
            cover_letter=cover_letter,
            job_id=job.id
        )
        db.session.add(application)
        db.session.commit()
        flash('Application submitted successfully.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('apply.html', job=job)

@app.route('/manage-jobs')
@login_required(role='employer')
def manage_jobs():
    jobs = Job.query.filter_by(posted_by=g.user.id).order_by(Job.created_at.desc()).all()
    return render_template('manage_jobs.html', jobs=jobs)

@app.route('/delete-job/<int:job_id>', methods=['POST'])
@login_required(role='employer')
def delete_job(job_id):
    job = Job.query.get_or_404(job_id)
    if job.posted_by != g.user.id and g.user.role != 'admin':
        flash('Cannot delete this job.', 'danger')
        return redirect(url_for('dashboard'))
    Application.query.filter_by(job_id=job.id).delete()
    db.session.delete(job)
    db.session.commit()
    flash('Job removed successfully.', 'success')
    return redirect(url_for('manage_jobs'))

@app.route('/admin/delete-user/<int:user_id>', methods=['POST'])
@login_required(role='admin')
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        flash('Cannot remove admin user.', 'warning')
        return redirect(url_for('dashboard'))
    jobs = Job.query.filter_by(posted_by=user.id).all()
    for job in jobs:
        Application.query.filter_by(job_id=job.id).delete()
        db.session.delete(job)
    Application.query.filter_by(applicant_email=user.email).delete()
    db.session.delete(user)
    db.session.commit()
    flash('User removed successfully.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/admin/delete-job/<int:job_id>', methods=['POST'])
@login_required(role='admin')
def admin_delete_job(job_id):
    job = Job.query.get_or_404(job_id)
    Application.query.filter_by(job_id=job.id).delete()
    db.session.delete(job)
    db.session.commit()
    flash('Job removed successfully.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/applications')
@login_required(role='employer')
def view_applications():
    employer_jobs = Job.query.filter_by(posted_by=g.user.id).all()
    job_ids = [job.id for job in employer_jobs]
    applications = Application.query.filter(Application.job_id.in_(job_ids)).order_by(Application.created_at.desc()).all()
    return render_template('applications.html', applications=applications, jobs={job.id: job for job in employer_jobs})

if __name__ == '__main__':
    app.run(debug=True)
