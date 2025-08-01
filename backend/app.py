from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import timedelta
import os
import logging
from logging.handlers import RotatingFileHandler

from models import db, User, Lesson, Question, LearningState
from auth import auth_bp
from api import api_bp

def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///ai_tutor.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-string-change-in-production')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)
    app.config['JWT_ALGORITHM'] = 'HS256'
    
    # Initialize extensions
    db.init_app(app)
    CORS(app, origins=['http://localhost:3000', 'http://127.0.0.1:3000'])
    jwt = JWTManager(app)
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Resource not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'error': 'Token has expired'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'error': 'Invalid token'}), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({'error': 'Authorization token is required'}), 401
    
    # Health check endpoint
    @app.route('/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'message': 'AI Tutor API is running',
            'version': '1.0.0'
        })
    
    # API info endpoint
    @app.route('/')
    def api_info():
        return jsonify({
            'name': 'AI Tutor API',
            'version': '1.0.0',
            'description': 'Adaptive Learning Platform for Rural Students',
            'endpoints': {
                'auth': '/auth',
                'api': '/api',
                'health': '/health'
            },
            'features': [
                'Multilingual support (English/Hindi)',
                'Adaptive learning with ML',
                'Offline-first architecture',
                'Progress tracking',
                'Text-to-speech integration'
            ]
        })
    
    # Initialize database
    with app.app_context():
        db.create_all()
        init_sample_data()
    
    # Configure logging
    if not app.debug and not app.testing:
        if not os.path.exists('logs'):
            os.mkdir('logs')
        file_handler = RotatingFileHandler('logs/ai_tutor.log', 
                                         maxBytes=10240, backupCount=10)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('AI Tutor startup')
    
    return app

def init_sample_data():
    """Initialize database with sample curriculum data"""
    # Check if data already exists
    if Lesson.query.first():
        return
    
    # Sample math lessons
    lessons_data = [
        {
            'id': 'basic_numbers',
            'subject': 'math',
            'title_en': 'Basic Numbers',
            'title_hi': 'मूलभूत संख्याएं',
            'content_en': '''Numbers are the foundation of mathematics. Let's start with understanding what numbers are and how we use them in everyday life.

Numbers help us count objects, measure quantities, and solve problems. The most basic numbers are called natural numbers: 1, 2, 3, 4, 5, and so on.

Key concepts:
- Counting numbers (1, 2, 3, ...)
- Zero (0) - represents nothing
- Place value - ones, tens, hundreds
- Comparing numbers using >, <, =

Practice counting objects around you and identifying which number is bigger or smaller.''',
            'content_hi': '''संख्याएं गणित की आधारशिला हैं। आइए समझते हैं कि संख्याएं क्या हैं और हम इन्हें दैनिक जीवन में कैसे उपयोग करते हैं।

संख्याएं हमें वस्तुओं को गिनने, मात्राओं को मापने और समस्याओं को हल करने में मदद करती हैं। सबसे बुनियादी संख्याओं को प्राकृतिक संख्याएं कहते हैं: 1, 2, 3, 4, 5, और इसी तरह आगे।

मुख्य अवधारणाएं:
- गिनती की संख्याएं (1, 2, 3, ...)
- शून्य (0) - कुछ भी नहीं दर्शाता
- स्थानीय मान - इकाई, दहाई, सैकड़ा
- संख्याओं की तुलना >, <, = का उपयोग करके

अपने आसपास की वस्तुओं को गिनने का अभ्यास करें और पहचानें कि कौन सी संख्या बड़ी या छोटी है।''',
            'difficulty_level': 1,
            'estimated_duration': 15,
            'dependencies': []
        },
        {
            'id': 'addition_basics',
            'subject': 'math',
            'title_en': 'Addition Basics',
            'title_hi': 'जोड़ की मूल बातें',
            'content_en': '''Addition is combining two or more numbers to get a total sum. It's one of the four basic operations in mathematics.

When we add numbers, we're essentially counting forward. For example:
- 3 + 2 = 5 (start with 3, count 2 more: 4, 5)
- 5 + 4 = 9 (start with 5, count 4 more: 6, 7, 8, 9)

Key concepts:
- Addition symbol (+)
- Sum or total (the answer)
- Addends (numbers being added)
- Commutative property: 3 + 2 = 2 + 3

Practice with objects like toys, fruits, or stones to visualize addition.''',
            'content_hi': '''जोड़ का मतलब है दो या अधिक संख्याओं को मिलाकर कुल योग निकालना। यह गणित की चार बुनियादी क्रियाओं में से एक है।

जब हम संख्याओं को जोड़ते हैं, तो हम वास्तव में आगे की ओर गिनती करते हैं। उदाहरण:
- 3 + 2 = 5 (3 से शुरू करें, 2 और गिनें: 4, 5)
- 5 + 4 = 9 (5 से शुरू करें, 4 और गिनें: 6, 7, 8, 9)

मुख्य अवधारणाएं:
- जोड़ का चिह्न (+)
- योग या कुल (उत्तर)
- जोड़े जाने वाली संख्याएं
- क्रमविनिमेय गुण: 3 + 2 = 2 + 3

जोड़ को समझने के लिए खिलौने, फल या पत्थरों जैसी वस्तुओं के साथ अभ्यास करें।''',
            'difficulty_level': 2,
            'estimated_duration': 20,
            'dependencies': ['basic_numbers']
        },
        {
            'id': 'subtraction_basics',
            'subject': 'math',
            'title_en': 'Subtraction Basics',
            'title_hi': 'घटाने की मूल बातें',
            'content_en': '''Subtraction is taking away one number from another to find the difference. It's the opposite of addition.

When we subtract, we're counting backward or removing objects. For example:
- 7 - 3 = 4 (start with 7, take away 3, left with 4)
- 10 - 6 = 4 (start with 10, take away 6, left with 4)

Key concepts:
- Subtraction symbol (-)
- Difference (the answer)
- Minuend (number we subtract from)
- Subtrahend (number we subtract)

Use physical objects to practice taking away and counting what remains.''',
            'content_hi': '''घटाना एक संख्या से दूसरी संख्या को निकालकर अंतर ज्ञात करना है। यह जोड़ने के विपरीत है।

जब हम घटाते हैं, तो हम पीछे की ओर गिनती करते हैं या वस्तुओं को हटाते हैं। उदाहरण:
- 7 - 3 = 4 (7 से शुरू करें, 3 निकालें, 4 बचे)
- 10 - 6 = 4 (10 से शुरू करें, 6 निकालें, 4 बचे)

मुख्य अवधारणाएं:
- घटाने का चिह्न (-)
- अंतर (उत्तर)
- घटावध्य (जिससे घटाते हैं)
- घटाक (जो घटाते हैं)

भौतिक वस्तुओं का उपयोग करके निकालने और बचे हुए की गिनती करने का अभ्यास करें।''',
            'difficulty_level': 2,
            'estimated_duration': 20,
            'dependencies': ['basic_numbers', 'addition_basics']
        }
    ]
    
    # Sample questions for each lesson
    questions_data = [
        # Basic Numbers questions
        {
            'lesson_id': 'basic_numbers',
            'question_en': 'Which number comes after 7?',
            'question_hi': '7 के बाद कौन सी संख्या आती है?',
            'options': ['6', '8', '9', '5'],
            'correct_answer': '8',
            'explanation_en': 'When counting forward, 8 comes after 7.',
            'explanation_hi': 'आगे गिनती करते समय, 7 के बाद 8 आता है।'
        },
        {
            'lesson_id': 'basic_numbers',
            'question_en': 'Which number is bigger: 5 or 3?',
            'question_hi': 'कौन सी संख्या बड़ी है: 5 या 3?',
            'options': ['5', '3', 'Both are same', 'Cannot tell'],
            'correct_answer': '5',
            'explanation_en': '5 is greater than 3 because it comes later in the counting sequence.',
            'explanation_hi': '5, 3 से बड़ा है क्योंकि यह गिनती के क्रम में बाद में आता है।'
        },
        # Addition questions
        {
            'lesson_id': 'addition_basics',
            'question_en': 'What is 4 + 3?',
            'question_hi': '4 + 3 क्या है?',
            'options': ['6', '7', '8', '5'],
            'correct_answer': '7',
            'explanation_en': 'When you add 4 and 3, you get 7.',
            'explanation_hi': 'जब आप 4 और 3 जोड़ते हैं, तो 7 मिलता है।'
        },
        {
            'lesson_id': 'addition_basics',
            'question_en': 'If you have 2 apples and get 5 more, how many do you have?',
            'question_hi': 'यदि आपके पास 2 सेब हैं और 5 और मिलते हैं, तो कुल कितने हैं?',
            'options': ['6', '7', '8', '5'],
            'correct_answer': '7',
            'explanation_en': '2 + 5 = 7 apples in total.',
            'explanation_hi': '2 + 5 = कुल 7 सेब।'
        },
        # Subtraction questions
        {
            'lesson_id': 'subtraction_basics',
            'question_en': 'What is 8 - 3?',
            'question_hi': '8 - 3 क्या है?',
            'options': ['4', '5', '6', '11'],
            'correct_answer': '5',
            'explanation_en': 'When you subtract 3 from 8, you get 5.',
            'explanation_hi': 'जब आप 8 से 3 घटाते हैं, तो 5 मिलता है।'
        },
        {
            'lesson_id': 'subtraction_basics',
            'question_en': 'If you have 10 toys and give away 4, how many are left?',
            'question_hi': 'यदि आपके पास 10 खिलौने हैं और 4 दे देते हैं, तो कितने बचे?',
            'options': ['5', '6', '7', '14'],
            'correct_answer': '6',
            'explanation_en': '10 - 4 = 6 toys left.',
            'explanation_hi': '10 - 4 = 6 खिलौने बचे।'
        }
    ]
    
    # Add lessons to database
    for lesson_data in lessons_data:
        lesson = Lesson(**lesson_data)
        lesson.set_dependencies(lesson_data['dependencies'])
        db.session.add(lesson)
    
    # Add questions to database
    for question_data in questions_data:
        question = Question(**question_data)
        question.set_options(question_data['options'])
        db.session.add(question)
    
    try:
        db.session.commit()
        print("Sample data initialized successfully!")
    except Exception as e:
        db.session.rollback()
        print(f"Error initializing sample data: {e}")

# Create app instance
app = create_app()

if __name__ == '__main__':
    # Development server
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('DEBUG', 'True').lower() == 'true'
    )