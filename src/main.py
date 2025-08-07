import os
import logging
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from src.models.podcast import db, PodcastMapping, RedirectLog, User
from src.models.settings import AppSettings
from src.routes.podcast import podcast_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///data/podcast_redirector.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Enable CORS for API endpoints
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Initialize database
    db.init_app(app)
    
    # Register blueprints
    app.register_blueprint(podcast_bp)
    
    # Create database tables and initialize data
    with app.app_context():
        # Ensure data directory exists
        os.makedirs('data', exist_ok=True)
        
        # Create all tables
        db.create_all()
        logger.info("Database tables created successfully")
        
        # Initialize default data if database is empty
        initialize_default_data()
    
    @app.route('/')
    def index():
        """Main landing page"""
        return '''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Podcast Redirector</title>
            <style>
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    margin: 0;
                    color: white;
                }
                .container {
                    text-align: center;
                    padding: 2rem;
                    max-width: 600px;
                }
                .logo {
                    font-size: 4rem;
                    margin-bottom: 1rem;
                }
                .title {
                    font-size: 2.5rem;
                    font-weight: 600;
                    margin-bottom: 1rem;
                }
                .subtitle {
                    font-size: 1.2rem;
                    opacity: 0.9;
                    margin-bottom: 2rem;
                }
                .links {
                    display: flex;
                    gap: 1rem;
                    justify-content: center;
                    flex-wrap: wrap;
                }
                .link {
                    background: rgba(255,255,255,0.2);
                    color: white;
                    text-decoration: none;
                    padding: 1rem 2rem;
                    border-radius: 8px;
                    font-weight: 500;
                    transition: all 0.2s ease;
                    border: 1px solid rgba(255,255,255,0.3);
                }
                .link:hover {
                    background: rgba(255,255,255,0.3);
                    transform: translateY(-2px);
                }
                .status {
                    margin-top: 2rem;
                    padding: 1rem;
                    background: rgba(255,255,255,0.1);
                    border-radius: 8px;
                    font-size: 0.9rem;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="logo">🎧</div>
                <h1 class="title">Podcast Redirector</h1>
                <p class="subtitle">Smart language-based podcast redirection system</p>
                
                <div class="links">
                    <a href="/qr" class="link">📱 QR Code Page</a>
                    <a href="/admin" class="link">⚙️ Admin Panel</a>
                </div>
                
                <div class="status">
                    ✅ System Status: Online<br>
                    🌍 Multi-language support with smart fallbacks<br>
                    📊 Real-time analytics and activity tracking
                </div>
            </div>
        </body>
        </html>
        '''
    
    @app.route('/qr')
    def qr_page():
        """QR code landing page with language detection"""
        return send_from_directory('src/static', 'qr.html')
    
    @app.route('/admin')
    def admin_login():
        """Admin login page"""
        if 'user_id' in session:
            return send_from_directory('src/static', 'admin.html')
        
        return '''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Admin Login - Podcast Redirector</title>
            <style>
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    margin: 0;
                }
                .login-container {
                    background: white;
                    padding: 2rem;
                    border-radius: 8px;
                    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                    width: 100%;
                    max-width: 400px;
                }
                .logo {
                    text-align: center;
                    font-size: 3rem;
                    margin-bottom: 1rem;
                }
                .title {
                    text-align: center;
                    color: #333;
                    margin-bottom: 2rem;
                    font-size: 1.5rem;
                    font-weight: 600;
                }
                .form-group {
                    margin-bottom: 1rem;
                }
                .form-label {
                    display: block;
                    margin-bottom: 0.5rem;
                    color: #333;
                    font-weight: 500;
                }
                .form-input {
                    width: 100%;
                    padding: 0.75rem;
                    border: 1px solid #ddd;
                    border-radius: 6px;
                    font-size: 1rem;
                    box-sizing: border-box;
                }
                .form-input:focus {
                    outline: none;
                    border-color: #667eea;
                    box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
                }
                .btn {
                    width: 100%;
                    background: #667eea;
                    color: white;
                    border: none;
                    padding: 0.75rem;
                    border-radius: 6px;
                    font-size: 1rem;
                    font-weight: 500;
                    cursor: pointer;
                    transition: background 0.2s ease;
                }
                .btn:hover {
                    background: #5a6fd8;
                }
                .error {
                    background: #f8d7da;
                    color: #721c24;
                    padding: 0.75rem;
                    border-radius: 6px;
                    margin-bottom: 1rem;
                    border: 1px solid #f5c6cb;
                }
                .back-link {
                    text-align: center;
                    margin-top: 1rem;
                }
                .back-link a {
                    color: #667eea;
                    text-decoration: none;
                }
                .back-link a:hover {
                    text-decoration: underline;
                }
            </style>
        </head>
        <body>
            <div class="login-container">
                <div class="logo">🎧</div>
                <h1 class="title">Admin Login</h1>
                
                <form method="POST" action="/login">
                    <div class="form-group">
                        <label class="form-label" for="username">Username</label>
                        <input type="text" class="form-input" id="username" name="username" required>
                    </div>
                    <div class="form-group">
                        <label class="form-label" for="password">Password</label>
                        <input type="password" class="form-input" id="password" name="password" required>
                    </div>
                    <button type="submit" class="btn">Login</button>
                </form>
                
                <div class="back-link">
                    <a href="/">← Back to Home</a>
                </div>
            </div>
        </body>
        </html>
        '''
    
    @app.route('/login', methods=['POST'])
    def login():
        """Handle admin login"""
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            return redirect(url_for('admin_login'))
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            logger.info(f"User {username} logged in successfully")
            return redirect(url_for('admin_login'))
        else:
            logger.warning(f"Failed login attempt for username: {username}")
            return redirect(url_for('admin_login'))
    
    @app.route('/logout')
    def logout():
        """Handle admin logout"""
        username = session.get('username', 'Unknown')
        session.clear()
        logger.info(f"User {username} logged out")
        return redirect(url_for('admin_login'))
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors"""
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors"""
        logger.error(f"Internal server error: {error}")
        return jsonify({'error': 'Internal server error'}), 500
    
    return app

def initialize_default_data():
    """Initialize default data if database is empty"""
    try:
        # Create admin user if it doesn't exist
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                password_hash=generate_password_hash('admin123'),
                is_admin=True
            )
            db.session.add(admin_user)
            logger.info("Created default admin user")
        
        # Set default language setting
        default_lang = AppSettings.get_setting('default_language')
        if not default_lang:
            AppSettings.set_setting('default_language', 'en', 'Default language for fallback redirects')
            logger.info("Set default language to English")
        
        # Add default mappings if none exist
        if PodcastMapping.query.count() == 0:
            default_mappings = [
                ('en', 'https://open.spotify.com/show/4rOoJ6Egrf8K2IrywzwOMk'),  # Joe Rogan Experience
                ('es', 'https://open.spotify.com/show/2MAi0BvDc6GTFvKFPXnkCL'),  # Spanish podcast
                ('fr', 'https://open.spotify.com/show/1VXcH8QHkjRcTCEd88U3ti'),  # French podcast
                ('de', 'https://open.spotify.com/show/6kAsbP8pxwaU2kPibKTuHE'),  # German podcast
                ('pt', 'https://open.spotify.com/show/0ofXAdFIQQRsCYj9754UFx'),  # Portuguese podcast
                ('nl', 'https://open.spotify.com/show/37i9dQZF1DX0XUsuxWHRQU'),  # Dutch podcast
            ]
            
            for language, podcast_link in default_mappings:
                mapping = PodcastMapping(language=language, podcast_link=podcast_link)
                db.session.add(mapping)
            
            logger.info(f"Added {len(default_mappings)} default podcast mappings")
        
        db.session.commit()
        logger.info("Default data initialization completed")
        
    except Exception as e:
        logger.error(f"Error initializing default data: {e}")
        db.session.rollback()

if __name__ == '__main__':
    app = create_app()
    
    # Get port from environment variable (Railway sets this)
    port = int(os.environ.get('PORT', 8000))
    
    logger.info(f"Starting Podcast Redirector on port {port}")
    logger.info("Available endpoints:")
    logger.info("  / - Main landing page")
    logger.info("  /qr - QR code page with language detection")
    logger.info("  /admin - Admin panel (login: admin/admin123)")
    logger.info("  /api/redirect/<language> - Language-based redirect API")
    
    # Run the application
    app.run(host='0.0.0.0', port=port, debug=False)

