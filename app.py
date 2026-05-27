from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from flask_migrate import Migrate
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
import logging
import os   

# LOGGER SET-UP CONFIGURATIONS
logging.basicConfig(
    filename="info.log",
    format='%(asctime)s %(levelname)s: %(message)s'
)

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

# PATH VARIABLES
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# FLASK APP SET-UP
app = Flask(__name__)

# APP CONFIGURATIONS
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///project.db"
app.config['SECRET_KEY'] = '759200'

# BCRYPT SETUP FOR PASSWORD HASHING
bcrypt = Bcrypt(app)

# LOGIN MANAGER SETUP
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# DATABASE SETUP
class Base(DeclarativeBase):
    pass

# INTIALIZE DATABASE
db = SQLAlchemy(model_class=Base)
migrate = Migrate(app, db)

db.init_app(app)

# MODELS SETUP
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# HELPER FUNCTIONS

# USER LOADER FOR LOGIN MANAGER
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# TO LOAD THE USER DATA
def load_data():
    if not os.path.exists('project.db'):
        db.create_all()
        logger.info("Database created successfully.")
    else:
        logger.info("Database already exists.")
    try:
        data = db.session.execute(db.select(Note).where(Note.user_id == current_user.id)).scalars().all()
        logger.info(f"Data loaded successfully for user_id: {current_user.id}")
    except Exception as e:
        logger.exception("Unable to load data!")
        data = []
    return data

# TO STORE THE USER DATA
def store_data(title, content):
    new_note = Note(
        title=title,
        content=content,
        user_id=current_user.id
    )
    db.session.add(new_note)
    db.session.commit()
    logger.info(f"Data stored successfully for user_id: {current_user.id}")
    return 'added successfully'

# TO STORE THE USER CREDENTIALS
def store_user(username, password):
    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    new_user = User(
        username=username,
        password=hashed_password
    )
    db.session.add(new_user)
    db.session.commit()
    logger.info(f"User {username} registered successfully.")
    return 'user added successfully'

# TO VERIFY THE USER CREDENTIALS
def verify_user(username, password):
    user = User.query.filter_by(username=username).first()
    if user and bcrypt.check_password_hash(user.password, password):
        logger.info(f"User {username} logged in successfully.")
        return user
    else:
        logger.warning(f"Failed login attempt for username: {username}")
        return None
    
#  ROUTES
@app.route('/')
@login_required
def home():
    data = load_data()
    return render_template('index.html', data=data)

@app.route('/signup', methods=['GET','POST'])
def sign_up():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists')
            logger.warning(f"Attempt to register with existing username: {username}")
            return redirect('/signup')
        store_user(username, password)
        return redirect('/login')
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_name = request.form.get('username','').strip()
        password = request.form.get('password', '').strip()
        user = verify_user(user_name,password)
        if user:
            login_user(user)
            return redirect('/')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/')

@app.route('/add_note', methods=['GET','POST'])
def add_note():
    if request.method == 'POST':
        title = request.form.get('title','').strip()
        content = request.form.get('content','').strip()
        store_data(title, content)
        return redirect('/')
    return render_template('add.html')

@app.route('/delete_note/<int:index>',methods=['POST'])
def delete_note(index):
    selected_note = db.get_or_404(Note, index)
    if selected_note:
        logger.info(f"Note {selected_note.title} deleted by user_id:{current_user.id}")
        db.session.delete(selected_note)
        db.session.commit()
    return redirect('/')

@app.route('/edit_note/<int:index>', methods=['GET','POST'])
def edit_note(index):
    selected_note = db.get_or_404(Note, index)
    if request.method == 'POST':
        selected_note.title = request.form.get('title','').strip()
        selected_note.content = request.form.get('content','').strip()
        db.session.commit()
        return redirect('/')
    return render_template('edit.html',selected_note=selected_note)

# APP START
if __name__ == '__main__':
    app.run(debug=True)