# cinema_pro.py - Complete Web-Based Cinema Booking System
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, make_response, g
from flask_socketio import SocketIO, emit
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import datetime
from datetime import timedelta
import random
import json
import uuid
import os
from functools import wraps

# Initialize Flask with the specific template folder name you are using
app = Flask(__name__, template_folder='templetes')

app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///cinema_pro.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_EXPIRATION'] = 7  # days

db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# ==========================================
# MODERN COLOR THEME
# ==========================================
THEME = {
    "primary": "#0A0A1F",
    "secondary": "#1A1A2E",
    "accent_primary": "#EC4899",
    "accent_secondary": "#8B5CF6",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",  # FIXED: Removed space before 'danger' to prevent KeyError
    "text_primary": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "vip": "#C084FC",
    "premium": "#F97316",
    "standard": "#3B82F6",
    "budget": "#06B6D4",
    "screen_glow": "#0EA5E9",
    "hover": "#22D3EE"
}

# ==========================================
# DATABASE MODELS
# ==========================================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20))
    loyalty_points = db.Column(db.Integer, default=100)
    favorite_genres = db.Column(db.Text, default='[]')
    role = db.Column(db.String(20), default='customer')
    avatar = db.Column(db.String(255), default='default_avatar.png')
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    reviews = db.relationship('Review', backref='user', lazy='dynamic')
    snack_orders = db.relationship('SnackOrder', backref='user', lazy='dynamic')
    
    def get_loyalty_tier(self):
        points = self.loyalty_points
        tiers = [
            (5000, {"tier": "DIAMOND", "color": "#E5E4E2", "multiplier": 1.5, "icon": "💎"}),
            (2000, {"tier": "PLATINUM", "color": "#E5E7EB", "multiplier": 1.3, "icon": "🔷"}),
            (1000, {"tier": "GOLD", "color": "#FBBF24", "multiplier": 1.2, "icon": "👑"}),
            (500, {"tier": "SILVER", "color": "#C0C0C0", "multiplier": 1.1, "icon": "⭐"}),
        ]
        for threshold, tier in tiers:
            if points >= threshold:
                return tier
        return {"tier": "BRONZE", "color": "#CD7F32", "multiplier": 1.0, "icon": "🎫"}

class Movie(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    genre = db.Column(db.String(100), nullable=False, index=True)
    duration = db.Column(db.Integer, nullable=False)
    rating = db.Column(db.Float, default=0)
    description = db.Column(db.Text)
    director = db.Column(db.String(100))
    cast = db.Column(db.Text)
    trailer_url = db.Column(db.String(500))
    poster_url = db.Column(db.String(500))
    backdrop_url = db.Column(db.String(500))
    is_3d = db.Column(db.Boolean, default=False)
    is_imax = db.Column(db.Boolean, default=False)
    is_available = db.Column(db.Boolean, default=True)
    release_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    # Relationships
    reviews = db.relationship('Review', backref='movie', lazy='dynamic')
    actors = db.relationship('Actor', secondary='movie_actor', backref='movies')
    directors = db.relationship('Director', secondary='movie_director', backref='movies')
    movie_genres = db.relationship('Genre', secondary='movie_genre', backref='movies')
    languages = db.relationship('Language', secondary='movie_language', backref='movies')
    
    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "genre": self.genre,
            "duration": self.duration,
            "rating": self.rating,
            "poster_url": self.poster_url or f"https://via.placeholder.com/300x450/{random.randint(0,999999)}",
            "is_3d": self.is_3d,
            "is_imax": self.is_imax,
            "is_available": self.is_available
        }

class CinemaHall(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    layout_map = db.Column(db.Text, nullable=False)
    screen_type = db.Column(db.String(50))
    capacity = db.Column(db.Integer, default=0)
    features = db.Column(db.Text)
    virtual_tour_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    def get_layout(self):
        return json.loads(self.layout_map)

class Showtime(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id'), nullable=False)
    hall_id = db.Column(db.Integer, db.ForeignKey('cinema_hall.id'), nullable=False)
    show_date = db.Column(db.Date, nullable=False, index=True)
    show_time = db.Column(db.String(20), nullable=False)
    base_price = db.Column(db.Float, default=250)
    dynamic_multiplier = db.Column(db.Float, default=1.0)
    is_house_full = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    movie = db.relationship('Movie', backref='showtimes', lazy='joined')
    hall = db.relationship('CinemaHall', backref='showtimes', lazy='joined')
    
    def get_occupancy(self):
        total = Seat.query.filter_by(showtime_id=self.id).count()
        booked = Seat.query.filter_by(showtime_id=self.id, is_booked=True).count()
        return booked / total if total > 0 else 0
    
    def update_dynamic_pricing(self):
        occ = self.get_occupancy()
        if occ > 0.85:
            self.dynamic_multiplier = 1.25
        elif occ > 0.70:
            self.dynamic_multiplier = 1.15
        elif occ > 0.50:
            self.dynamic_multiplier = 1.05
        else:
            self.dynamic_multiplier = 1.0

class Seat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    showtime_id = db.Column(db.Integer, db.ForeignKey('showtime.id'), nullable=False)
    seat_id = db.Column(db.String(10), nullable=False, index=True)
    seat_type = db.Column(db.String(20), default='standard', index=True)
    row = db.Column(db.String(5), nullable=False)
    number = db.Column(db.Integer, nullable=False)
    is_booked = db.Column(db.Boolean, default=False, index=True)
    price = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    def get_color(self):
        if self.is_booked: return THEME["text_secondary"]
        colors = {
            'vip': THEME["vip"],
            'premium': THEME["premium"],
            'standard': THEME["standard"],
            'budget': THEME["budget"],
            'recliner': THEME["accent_primary"],
            'sofa': THEME["accent_secondary"],
            'lounger': THEME["warning"],
            'gold': THEME["warning"],
            'platinum': THEME["text_secondary"]
        }
        return colors.get(self.seat_type, THEME["standard"])

class Booking(db.Model):
    id = db.Column(db.String(50), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    showtime_id = db.Column(db.Integer, db.ForeignKey('showtime.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    original_amount = db.Column(db.Float, nullable=False)
    loyalty_used = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='confirmed', index=True)
    payment_method = db.Column(db.String(50))
    transaction_id = db.Column(db.String(100), unique=True)
    booking_time = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    qr_code = db.Column(db.String(200))
    is_checked_in = db.Column(db.Boolean, default=False)
    
    user = db.relationship('User', backref='bookings', lazy='joined')
    showtime = db.relationship('Showtime', backref='bookings', lazy='joined')
    
    # Relationships
    tickets = db.relationship('Ticket', backref='booking', lazy='dynamic')
    payments = db.relationship('Payment', backref='booking', lazy='dynamic')
    snack_orders = db.relationship('SnackOrder', backref='booking', lazy='dynamic')

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), default='info')
    is_read = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    user = db.relationship('User', backref='notifications', lazy='joined')

# ==========================================
# NEW CLASSES (EXPANSION)
# ==========================================

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.String(50), db.ForeignKey('booking.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='pending')
    transaction_id = db.Column(db.String(100), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.String(50), db.ForeignKey('booking.id'), nullable=False)
    seat_id = db.Column(db.String(10), nullable=False)
    qr_code = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active')  # active, used, cancelled
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id'), nullable=False)
    rating = db.Column(db.Float, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Snack(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50))  # Popcorn, Drink, Candy
    image_url = db.Column(db.String(500))
    is_available = db.Column(db.Boolean, default=True)

class SnackOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.String(50), db.ForeignKey('booking.id'), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    snack_id = db.Column(db.Integer, db.ForeignKey('snack.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    price_per_unit = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    snack = db.relationship('Snack', backref='orders')

class Coupon(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    discount_percentage = db.Column(db.Float, default=0)
    max_discount = db.Column(db.Float, default=0)
    valid_until = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)

class Actor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    photo_url = db.Column(db.String(500))
    bio = db.Column(db.Text)

class Director(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    photo_url = db.Column(db.String(500))
    bio = db.Column(db.Text)

class Genre(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    slug = db.Column(db.String(50), unique=True, nullable=False)

class Language(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    code = db.Column(db.String(10), unique=True, nullable=False)

# Association Tables
movie_actor = db.Table('movie_actor',
    db.Column('movie_id', db.Integer, db.ForeignKey('movie.id'), primary_key=True),
    db.Column('actor_id', db.Integer, db.ForeignKey('actor.id'), primary_key=True)
)

movie_director = db.Table('movie_director',
    db.Column('movie_id', db.Integer, db.ForeignKey('movie.id'), primary_key=True),
    db.Column('director_id', db.Integer, db.ForeignKey('director.id'), primary_key=True)
)

movie_genre = db.Table('movie_genre',
    db.Column('movie_id', db.Integer, db.ForeignKey('movie.id'), primary_key=True),
    db.Column('genre_id', db.Integer, db.ForeignKey('genre.id'), primary_key=True)
)

movie_language = db.Table('movie_language',
    db.Column('movie_id', db.Integer, db.ForeignKey('movie.id'), primary_key=True),
    db.Column('language_id', db.Integer, db.ForeignKey('language.id'), primary_key=True)
)

# ==========================================
# AUTHENTICATION HELPERS
# ==========================================
def create_token(user_id):
    payload = {
        'user_id': user_id,
        'exp': datetime.datetime.utcnow() + timedelta(days=app.config['JWT_EXPIRATION']),
        'iat': datetime.datetime.utcnow(),
        'session_id': str(uuid.uuid4())
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

def verify_token(token):
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload['user_id']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.cookies.get('token')
        if not token:
            return jsonify({'success': False, 'message': 'Authentication required'}), 401
        
        user_id = verify_token(token)
        if not user_id:
            response = jsonify({'success': False, 'message': 'Invalid or expired token'}), 401
            return response
        
        g.user = User.query.get(user_id)
        if not g.user or not g.user.is_active:
            return jsonify({'success': False, 'message': 'User account not active'}), 401
        
        return f(*args, **kwargs)
    return decorated_function

# ==========================================
# INITIALIZATION & SEED DATA
# ==========================================
def init_data():
    db.create_all()
    
    # Create admin user
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            password_hash=generate_password_hash('admin123'),
            name='Administrator',
            email='admin@cinema.com',
            role='admin'
        )
        db.session.add(admin)
    
    # Premium Halls with realistic layouts
    hall_configs = [
        {
            "name": "IMAX Grand (Hall 1)",
            "layout_map": '["____VVVVVVVV____","___PPPPPPPPPP___","__RRRRRRRRRRRR__","_SSSSSSSSSSSSSS_","SSSSSSSSSSSSSSSS","BBBBBBBBBBBBBBBB"]',
            "screen_type": "IMAX Laser 4K",
            "capacity": 240,
            "features": json.dumps(["IMAX Laser", "Dolby Atmos", "Recliner Seats", "Premium Food Service", "Bar Lounge"])
        },
        {
            "name": "Premium PXL (Hall 2)",
            "layout_map": '["___VVVVVV___","__PPPPPPPP__","_RRRRRRRR_","SSSSSSSSSSSS","SSSSSSSSSSSS","BBBBBBBBBBBB"]',
            "screen_type": "4K Laser Projection",
            "capacity": 180,
            "features": json.dumps(["4K Laser", "Dolby Atmos", "Premium Recliners", "In-Seat Dining"])
        },
        {
            "name": "Classic (Hall 3)",
            "layout_map": '["___VVV___","__PPP__","_SSSSS_","SSSSSSSS","BBBBBBBB"]',
            "screen_type": "Standard Digital",
            "capacity": 120,
            "features": json.dumps(["Digital Projection", "Dolby Digital", "Comfortable Seating"])
        }
    ]
    
    for hall_data in hall_configs:
        if not CinemaHall.query.filter_by(name=hall_data["name"]).first():
            hall = CinemaHall(**hall_data)
            db.session.add(hall)
    
    # Blockbuster movies with real data
    movies_data = [
        {
            "title": "Dune: Part Two",
            "genre": "Sci-Fi",
            "duration": 166,
            "rating": 8.8,
            "poster_url": "https://image.tmdb.org/t/p/w500/8b8R8l88Qje9dn9OE8PY05Nxl1X.jpg",
            "backdrop_url": "https://image.tmdb.org/t/p/w1280/1u1EmNCvkg6p9rHy9Uu6AFWLQU6.jpg",
            "is_imax": True,
            "is_3d": False,
            "description": "Paul Atreides unites with Chani and the Fremen while seeking revenge against the conspirators who destroyed his family.",
            "director": "Denis Villeneuve",
            "cast": "Timothée Chalamet, Zendaya, Rebecca Ferguson"
        },
        {
            "title": "Avatar: The Way of Water",
            "genre": "Sci-Fi",
            "duration": 192,
            "rating": 9.2,
            "poster_url": "https://image.tmdb.org/t/p/w500/t6HIqrRAclMCA60NsSblqeXpn9Q.jpg",
            "backdrop_url": "https://image.tmdb.org/t/p/w1280/5gPQKfzj7vIkbqgF71k9EBv8LqJ.jpg",
            "is_imax": True,
            "is_3d": True,
            "description": "Jake Sully and Ney'tiri have formed a family and are doing everything to stay together, but they must leave their home and explore the regions of Pandora.",
            "director": "James Cameron",
            "cast": "Sam Worthington, Zoe Saldana, Sigourney Weaver"
        },
        {
            "title": "Oppenheimer",
            "genre": "Drama",
            "duration": 180,
            "rating": 8.7,
            "poster_url": "https://image.tmdb.org/t/p/w500/8Gxv8gSFCU0XGDykEGv7zR1n2ua.jpg",
            "backdrop_url": "https://image.tmdb.org/t/p/w1280/9j2PtTj6Btv7X9eCwXz8fpgB3SY.jpg",
            "is_imax": True,
            "is_3d": False,
            "description": "The story of American scientist J. Robert Oppenheimer and his role in the development of the atomic bomb.",
            "director": "Christopher Nolan",
            "cast": "Cillian Murphy, Emily Blunt, Robert Downey Jr."
        },
        {
            "title": "John Wick: Chapter 4",
            "genre": "Action",
            "duration": 169,
            "rating": 8.5,
            "poster_url": "https://image.tmdb.org/t/p/w500/vZloFAK7NmvMGKE7VkF5UHaz0I.jpg",
            "backdrop_url": "https://image.tmdb.org/t/p/w1280/h8g2n5pgD5I6sJ9kRPGSPvRhNQ0.jpg",
            "is_imax": False,
            "is_3d": False,
            "description": "John Wick uncovers a path to defeating The High Table, but before he can earn his freedom, he must face a new enemy.",
            "director": "Chad Stahelski",
            "cast": "Keanu Reeves, Laurence Fishburne, Ian McShane"
        }
    ]
    
    for movie_data in movies_data:
        if not Movie.query.filter_by(title=movie_data["title"]).first():
            movie = Movie(**movie_data)
            db.session.add(movie)
    
    # Generate showtimes for next 14 days
    if Showtime.query.count() == 0:
        movies = Movie.query.all()
        halls = CinemaHall.query.all()
        time_slots = ["10:00 AM", "1:30 PM", "4:00 PM", "7:00 PM", "10:30 PM"]
        
        today = datetime.date.today()
        for i in range(14):
            show_date = today + timedelta(days=i)
            for movie in movies:
                for hall in random.sample(halls, min(2, len(halls))):
                    for time_slot in random.sample(time_slots, random.randint(2, 3)):
                        showtime = Showtime(
                            movie_id=movie.id,
                            hall_id=hall.id,
                            show_date=show_date,
                            show_time=time_slot,
                            base_price=350 if hall.screen_type == "IMAX Laser 4K" else 250
                        )
                        db.session.add(showtime)
        
        # Update dynamic pricing
        for showtime in Showtime.query.all():
            showtime.update_dynamic_pricing()
    
    db.session.commit()

# ==========================================
# CONTEXT PROCESSOR
# ==========================================
@app.context_processor
def inject_theme():
    return {'theme': THEME}

def get_current_user():
    token = request.cookies.get('token')
    if token:
        user_id = verify_token(token)
        if user_id:
            return User.query.get(user_id)
    return None

# ==========================================
# ROUTES
# ==========================================
@app.route('/')
def index():
    current_user = get_current_user()
    
    # Get featured movies
    featured_movies = Movie.query.filter_by(is_available=True).order_by(Movie.rating.desc()).limit(8).all()
    
    # Get user's favorite genre movies
    recommended_movies = []
    if current_user and current_user.favorite_genres:
        fav_genres = json.loads(current_user.favorite_genres)
        if fav_genres:
            recommended_movies = Movie.query.filter(
                Movie.genre.in_(fav_genres),
                Movie.is_available == True
            ).order_by(Movie.rating.desc()).limit(6).all()
    
    # Get all genres
    genres = db.session.query(Movie.genre).distinct().all()
    genres = [g[0] for g in genres]
    
    return render_template('index.html', 
                         current_user=current_user,
                         featured_movies=featured_movies,
                         recommended_movies=recommended_movies,
                         genres=genres)

@app.route('/movie/<int:movie_id>')
def movie_details(movie_id):
    current_user = get_current_user()
    movie = Movie.query.get_or_404(movie_id)
    
    # Get showtimes grouped by date
    showtimes = Showtime.query.filter_by(movie_id=movie_id).filter(
        Showtime.show_date >= datetime.date.today()
    ).all()
    
    # Group by date
    showtimes_by_date = {}
    for st in showtimes:
        date_str = st.show_date.strftime("%A, %b %d, %Y")
        if date_str not in showtimes_by_date:
            showtimes_by_date[date_str] = []
        showtimes_by_date[date_str].append(st)
    
    # Sort dates
    sorted_dates = sorted(showtimes_by_date.keys(), 
                         key=lambda x: datetime.datetime.strptime(x, "%A, %b %d, %Y"))
    sorted_showtimes = {date: showtimes_by_date[date] for date in sorted_dates}
    
    return render_template('movie_details.html', 
                         current_user=current_user,
                         movie=movie, 
                         showtimes_by_date=sorted_showtimes)

@app.route('/bookings')
def bookings_page():
    current_user = get_current_user()
    if not current_user:
        return redirect(url_for('index'))
    return render_template('bookings.html', current_user=current_user)

# Placeholder routes to prevent 404s
@app.route('/movies')
def movies_page():
    return redirect(url_for('index'))

@app.route('/events')
def events_page():
    return redirect(url_for('index'))

@app.route('/offers')
def offers_page():
    return redirect(url_for('index'))

@app.route('/api/showtime/<int:showtime_id>/seats')
def get_seats(showtime_id):
    showtime = Showtime.query.get_or_404(showtime_id)
    
    # Generate seats if not exists
    if Seat.query.filter_by(showtime_id=showtime_id).count() == 0:
        layout = showtime.hall.get_layout()
        base_prices = {
            'vip': 650, 'premium': 450, 'recliner': 550, 
            'standard': 250, 'budget': 180, 'sofa': 350, 'lounger': 500
        }
        
        for r_idx, row_str in enumerate(layout):
            row_char = chr(65 + r_idx)
            seat_num = 1
            
            for ch in row_str:
                if ch == '_':
                    continue
                
                seat_type = {
                    'V': 'vip', 'P': 'premium', 'R': 'recliner',
                    'S': 'standard', 'B': 'budget'
                }.get(ch, 'standard')
                
                seat = Seat(
                    showtime_id=showtime_id,
                    seat_id=f"{row_char}{seat_num}",
                    seat_type=seat_type,
                    row=row_char,
                    number=seat_num,
                    price=base_prices[seat_type] * showtime.dynamic_multiplier
                )
                db.session.add(seat)
                seat_num += 1
        
        db.session.commit()
    
    seats = Seat.query.filter_by(showtime_id=showtime_id).order_by(Seat.row, Seat.number).all()
    
    return jsonify([{
        'id': s.seat_id,
        'type': s.seat_type,
        'row': s.row,
        'number': s.number,
        'price': round(s.price, 2),
        'is_booked': s.is_booked,
        'color': s.get_color()
    } for s in seats])

@app.route('/api/book', methods=['POST'])
@login_required
def create_booking():
    data = request.json
    showtime_id = data.get('showtime_id')
    seat_ids = data.get('seat_ids', [])
    use_loyalty = data.get('use_loyalty', False)
    
    if not showtime_id or not seat_ids:
        return jsonify({'success': False, 'message': 'Invalid booking data'}), 400
    
    showtime = Showtime.query.get(showtime_id)
    if not showtime:
        return jsonify({'success': False, 'message': 'Showtime not found'}), 404
    
    # Check seat availability with locking
    seats = Seat.query.filter(
        Seat.showtime_id == showtime_id,
        Seat.seat_id.in_(seat_ids)
    ).with_for_update().all()
    
    if len(seats) != len(seat_ids):
        return jsonify({'success': False, 'message': 'Some seats not found'}), 400
    
    for seat in seats:
        if seat.is_booked:
            return jsonify({'success': False, 'message': f'Seat {seat.seat_id} is already booked'}), 409
    
    # Calculate pricing
    original_amount = sum(seat.price for seat in seats)
    loyalty_used = 0
    
    if use_loyalty:
        loyalty_used = min(g.user.loyalty_points, original_amount)
    
    final_amount = max(0, original_amount - loyalty_used)
    
    # Create unique booking ID
    booking_id = f"BK{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(1000,9999)}"
    
    # Create booking
    booking = Booking(
        id=booking_id,
        user_id=g.user.id,
        showtime_id=showtime_id,
        total_amount=round(final_amount, 2),
        original_amount=round(original_amount, 2),
        loyalty_used=round(loyalty_used, 2),
        qr_code=f"qr_{booking_id}.png",
        status='confirmed'
    )
    
    # Book seats
    for seat in seats:
        seat.is_booked = True
    
    # Update user loyalty
    if use_loyalty:
        g.user.loyalty_points -= int(loyalty_used)
    
    # Earn loyalty points
    points_earned = int(len(seats) * 15 + final_amount // 100 * 3)
    g.user.loyalty_points += points_earned
    
    # Update showtime dynamic pricing
    showtime.update_dynamic_pricing()
    
    # Create notification
    notification = Notification(
        user_id=g.user.id,
        message=f"🎉 Booking confirmed for '{showtime.movie.title}'! Earned {points_earned} loyalty points.",
        notification_type='success'
    )
    
    db.session.add(booking)
    db.session.add(notification)
    db.session.commit()
    
    # Emit real-time update
    socketio.emit('booking_confirmed', {
        'showtime_id': showtime_id,
        'seat_ids': seat_ids,
        'booking_id': booking_id
    })
    
    return jsonify({
        'success': True,
        'booking_id': booking_id,
        'total_amount': final_amount,
        'loyalty_used': loyalty_used,
        'points_earned': points_earned,
        'loyalty_balance': g.user.loyalty_points
    })

@app.route('/api/bookings')
@login_required
def get_bookings():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    bookings = Booking.query.filter_by(user_id=g.user.id).order_by(
        Booking.booking_time.desc()
    ).paginate(page=page, per_page=per_page)
    
    return jsonify({
        'bookings': [{
            'id': b.id,
            'movie_title': b.showtime.movie.title,
            'hall_name': b.showtime.hall.name,
            'show_date': b.showtime.show_date.isoformat(),
            'show_time': b.showtime.show_time,
            'total_amount': b.total_amount,
            'status': b.status,
            'booking_time': b.booking_time.isoformat(),
            'qr_code': b.qr_code,
            'is_checked_in': b.is_checked_in
        } for b in bookings.items],
        'total_pages': bookings.pages,
        'current_page': bookings.page,
        'total_bookings': bookings.total
    })

@app.route('/auth/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not check_password_hash(user.password_hash, data['password']):
        return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    
    if not user.is_active:
        return jsonify({'success': False, 'message': 'Account is deactivated'}), 403
    
    # Update last login
    user.last_login = datetime.datetime.utcnow()
    db.session.commit()
    
    token = create_token(user.id)
    response = jsonify({
        'success': True,
        'user': {
            'name': user.name,
            'username': user.username,
            'email': user.email,
            'loyalty_tier': user.get_loyalty_tier()
        }
    })
    
    # Set secure cookie
    response.set_cookie(
        'token',
        token,
        httponly=True,
        secure=not app.debug,
        samesite='Strict',
        max_age=app.config['JWT_EXPIRATION'] * 24 * 60 * 60
    )
    
    return response

@app.route('/auth/register', methods=['POST'])
def register():
    data = request.json
    
    # Validation
    if len(data.get('username', '')) < 3:
        return jsonify({'success': False, 'message': 'Username must be at least 3 characters'}), 400
    
    if len(data.get('password', '')) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters'}), 400
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'success': False, 'message': 'Username already exists'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'success': False, 'message': 'Email already registered'}), 400
    
    user = User(
        username=data['username'],
        password_hash=generate_password_hash(data['password']),
        name=data['name'],
        email=data['email'],
        phone=data.get('phone', ''),
        favorite_genres=json.dumps(data.get('favorite_genres', []))
    )
    
    db.session.add(user)
    db.session.commit()
    
    # Create welcome notification
    notification = Notification(
        user_id=user.id,
        message=f"🎉 Welcome to CinePro, {user.name}! You've received 100 welcome points.",
        notification_type='welcome'
    )
    db.session.add(notification)
    db.session.commit()
    
    token = create_token(user.id)
    response = jsonify({'success': True, 'user': user.name})
    response.set_cookie(
        'token',
        token,
        httponly=True,
        secure=not app.debug,
        samesite='Strict',
        max_age=app.config['JWT_EXPIRATION'] * 24 * 60 * 60
    )
    
    return response

@app.route('/auth/logout', methods=['POST'])
def logout():
    response = jsonify({'success': True})
    response.delete_cookie('token')
    return response

# ==========================================
# WEBSOCKET HANDLERS
# ==========================================
@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Client disconnected: {request.sid}')

@socketio.on('select_seat')
def handle_seat_selection(data):
    emit('seat_selected', data, broadcast=True, skip_sid=request.sid)

@socketio.on('release_seat')
def handle_seat_release(data):
    emit('seat_released', data, broadcast=True, skip_sid=request.sid)

# ==========================================
# MAIN
# ==========================================
if __name__ == '__main__':
    with app.app_context():
        init_data()
    
    socketio.run(
        app,
        debug=True,
        host='0.0.0.0',
        port=5000,
        allow_unsafe_werkzeug=True
    )