# Cinema Pro 🎬

A modern, full-featured web-based cinema booking system built with Flask.

## 🌟 Features

- **Modern UI/UX**: Sleek, responsive design with a dark theme, glassmorphism effects, and smooth animations.
- **User Accounts**: Registration, login, and profile management with loyalty tiers (Bronze to Diamond).
- **Movie Browsing**: Browse featured movies, view details, trailers, and cast information.
- **Smart Booking System**:
  - Visual seat selection with different seat types (VIP, Premium, Standard, etc.).
  - Real-time seat availability updates using WebSockets.
  - Dynamic pricing based on demand and seat type.
- **Loyalty Program**: Earn points on bookings and redeem them for discounts.
- **Interactive Elements**:
  - 3D tilt effects on movie cards.
  - "Surprise Me" feature for random movie selection.
  - Konami code easter egg!

## 🛠️ Tech Stack

- **Backend**: Python, Flask, SQLAlchemy
- **Database**: SQLite
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Real-time**: Flask-SocketIO
- **Authentication**: JWT (JSON Web Tokens)

## 🚀 Installation

1.  **Clone the repository** (or extract the project files).

2.  **Create a virtual environment**:
    ```bash
    python -m venv venv
    ```

3.  **Activate the virtual environment**:
    - Windows:
      ```bash
      venv\Scripts\activate
      ```
    - macOS/Linux:
      ```bash
      source venv/bin/activate
      ```

4.  **Install dependencies**:
    ```bash
    pip install flask flask-sqlalchemy flask-socketio pyjwt
    ```
    *(Note: Ensure you have all necessary packages installed. You might need to install `eventlet` or `gevent` for SocketIO depending on your setup).*

5.  **Initialize the Database**:
    The application automatically initializes the database and seeds it with sample data (movies, halls, showtimes) on the first run.

## 🏃‍♂️ Running the Application

1.  **Start the server**:
    ```bash
    python cinema.py
    ```

2.  **Open your browser**:
    Navigate to `http://localhost:5000`

## 📂 Project Structure

- `cinema.py`: Main application file containing routes, models, and logic.
- `templetes/`: HTML templates for the application.
  - `base.html`: Base template with common layout.
  - `index.html`: Home page.
  - `movie_details.html`: Movie details and booking interface.
  - `bookings.html`: User bookings page.
- `static/`: Static assets (CSS, JS, images).
- `instance/`: Contains the SQLite database (`cinema_pro.db`).

## 🔑 Default Accounts

- **Admin**:
  - Username: `admin`
  - Password: `admin123`

## 🎨 Color Theme

The application uses a modern dark theme with the following primary colors:
- Primary: `#0A0A1F`
- Accent: `#EC4899` (Pink) & `#8B5CF6` (Purple)
