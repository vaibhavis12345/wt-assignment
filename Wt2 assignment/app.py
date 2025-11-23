from flask import Flask, render_template, redirect, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import uuid

app = Flask(__name__)
app.secret_key = "your_secret_key"

# Upload configuration
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database setup
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150))
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(200))
    gender = db.Column(db.String(10))
    dob = db.Column(db.String(20))
    country = db.Column(db.String(50))
    interests = db.Column(db.String(200))
    bio = db.Column(db.Text)
    photo = db.Column(db.String(200))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        gender = request.form.get('gender', '')
        dob = request.form['dob']
        country = request.form['country']
        interests = ', '.join(request.form.getlist('interests'))
        bio = request.form['bio']
        # Handle uploaded photo (optional)
        photo_file = request.files.get('photo')
        photo_path = None
        if photo_file and photo_file.filename:
            filename = secure_filename(photo_file.filename)
            ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
            if ext in ALLOWED_EXTENSIONS:
                unique_name = f"{uuid.uuid4().hex}.{ext}"
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                photo_file.save(save_path)
                # store path relative to static folder
                photo_path = os.path.join('uploads', unique_name).replace('\\', '/')
            else:
                flash('Unsupported image format. Allowed: png, jpg, jpeg, gif', 'error')
                return render_template('register.html')

        if password != confirm_password:
            flash("Passwords do not match!", "error")
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash("Email already registered. Please Login.", "error")
            return redirect(url_for('login'))

        hashed_password = generate_password_hash(password)
        user = User(name=name, email=email, password=hashed_password, gender=gender,
                dob=dob, country=country, interests=interests, bio=bio, photo=photo_path)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for('login'))
    countries = ['India', 'USA', 'UK', 'Canada', 'Australia']
    interests = ['Reading', 'Swimming', 'Travelling']
    return render_template('register.html', countries=countries, interests=interests)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect(url_for('resume'))
        else:
            flash("Invalid credentials or registration not done!", "error")
            return render_template('login.html')
    return render_template('login.html')

@app.route('/resume')
def resume():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = db.session.get(User, session['user_id'])
    if not user:
        flash("User not found.", "error")
        return redirect(url_for('login'))
    # Safely handle empty or missing interests
    interests_list = []
    if user.interests:
        interests_list = [i.strip() for i in user.interests.split(',') if i.strip()]
    return render_template('resume.html', user=user, interests_list=interests_list)


@app.route('/edit', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = db.session.get(User, session['user_id'])
    if not user:
        flash('User not found.', 'error')
        return redirect(url_for('login'))

    countries = ['India', 'USA', 'UK', 'Canada', 'Australia']
    interests_options = ['Reading', 'Swimming', 'Travelling']

    if request.method == 'POST':
        user.name = request.form.get('name', user.name)
        user.email = request.form.get('email', user.email)
        # Only update password if provided
        pwd = request.form.get('password')
        confirm = request.form.get('confirm_password')
        if pwd:
            if pwd != confirm:
                flash('Passwords do not match!', 'error')
                return render_template('edit.html', user=user, countries=countries, interests=interests_options)
            user.password = generate_password_hash(pwd)

        user.gender = request.form.get('gender', user.gender)
        user.dob = request.form.get('dob', user.dob)
        user.country = request.form.get('country', user.country)
        user.interests = ', '.join(request.form.getlist('interests'))
        user.bio = request.form.get('bio', user.bio)

        # Handle new uploaded photo
        photo_file = request.files.get('photo')
        if photo_file and photo_file.filename:
            filename = secure_filename(photo_file.filename)
            ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
            if ext in ALLOWED_EXTENSIONS:
                unique_name = f"{uuid.uuid4().hex}.{ext}"
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                photo_file.save(save_path)
                new_photo_rel = os.path.join('uploads', unique_name).replace('\\', '/')
                # delete old photo file if it's in uploads
                if user.photo and user.photo.startswith('uploads'):
                    try:
                        old_path = os.path.join(app.root_path, 'static', user.photo)
                        if os.path.exists(old_path):
                            os.remove(old_path)
                    except Exception:
                        pass
                user.photo = new_photo_rel
            else:
                flash('Unsupported image format. Allowed: png, jpg, jpeg, gif', 'error')
                return render_template('edit.html', user=user, countries=countries, interests=interests_options)

        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('resume'))

    # GET: pre-fill form
    return render_template('edit.html', user=user, countries=countries, interests=interests_options)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash("Logged out successfully.", "success")
    return redirect(url_for('index'))

# Ensure database tables exist before the app starts

if __name__ == "__main__":
    # Create DB tables if they don't exist then start the app
    with app.app_context():
        db.create_all()
    app.run(debug=True)
