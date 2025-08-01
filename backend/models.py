from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json

db = SQLAlchemy()

class User(db.Model):
    """User model for student authentication and profile management"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    preferred_language = db.Column(db.String(10), default='en')  # 'en' or 'hi'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    quiz_attempts = db.relationship('QuizAttempt', backref='user', lazy=True, cascade='all, delete-orphan')
    learning_state = db.relationship('LearningState', backref='user', uselist=False, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set the user's password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches the hash"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert user object to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'preferred_language': self.preferred_language,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

class Lesson(db.Model):
    """Lesson model for storing curriculum content"""
    __tablename__ = 'lessons'
    
    id = db.Column(db.String(50), primary_key=True)  # e.g., 'fractions'
    subject = db.Column(db.String(50), nullable=False)  # e.g., 'math', 'science'
    title_en = db.Column(db.String(200), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    content_en = db.Column(db.Text, nullable=False)
    content_hi = db.Column(db.Text, nullable=False)
    difficulty_level = db.Column(db.Integer, default=1)  # 1-5 scale
    estimated_duration = db.Column(db.Integer, default=15)  # minutes
    dependencies = db.Column(db.Text)  # JSON string of prerequisite lesson IDs
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    quiz_attempts = db.relationship('QuizAttempt', backref='lesson', lazy=True)
    questions = db.relationship('Question', backref='lesson', lazy=True, cascade='all, delete-orphan')
    
    def get_dependencies(self):
        """Get list of prerequisite lesson IDs"""
        if self.dependencies:
            return json.loads(self.dependencies)
        return []
    
    def set_dependencies(self, deps_list):
        """Set prerequisite lesson IDs"""
        self.dependencies = json.dumps(deps_list)
    
    def to_dict(self, language='en'):
        """Convert lesson to dictionary in specified language"""
        title_key = f'title_{language}'
        content_key = f'content_{language}'
        
        return {
            'id': self.id,
            'subject': self.subject,
            'title': getattr(self, title_key, self.title_en),
            'content': getattr(self, content_key, self.content_en),
            'difficulty_level': self.difficulty_level,
            'estimated_duration': self.estimated_duration,
            'dependencies': self.get_dependencies(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Question(db.Model):
    """Question model for quiz questions"""
    __tablename__ = 'questions'
    
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.String(50), db.ForeignKey('lessons.id'), nullable=False)
    question_en = db.Column(db.Text, nullable=False)
    question_hi = db.Column(db.Text, nullable=False)
    options = db.Column(db.Text, nullable=False)  # JSON string of options
    correct_answer = db.Column(db.String(200), nullable=False)
    explanation_en = db.Column(db.Text)
    explanation_hi = db.Column(db.Text)
    
    def get_options(self):
        """Get list of answer options"""
        return json.loads(self.options)
    
    def set_options(self, options_list):
        """Set answer options"""
        self.options = json.dumps(options_list)
    
    def to_dict(self, language='en'):
        """Convert question to dictionary in specified language"""
        question_key = f'question_{language}'
        explanation_key = f'explanation_{language}'
        
        return {
            'id': self.id,
            'lesson_id': self.lesson_id,
            'question': getattr(self, question_key, self.question_en),
            'options': self.get_options(),
            'correct_answer': self.correct_answer,
            'explanation': getattr(self, explanation_key, self.explanation_en)
        }

class QuizAttempt(db.Model):
    """Quiz attempt model for tracking student performance"""
    __tablename__ = 'quiz_attempts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    lesson_id = db.Column(db.String(50), db.ForeignKey('lessons.id'), nullable=False)
    score = db.Column(db.Float, nullable=False)  # 0-100
    total_questions = db.Column(db.Integer, nullable=False)
    correct_answers = db.Column(db.Integer, nullable=False)
    time_spent = db.Column(db.Integer)  # seconds
    answers = db.Column(db.Text)  # JSON string of user answers
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_answers(self):
        """Get user's answers"""
        if self.answers:
            return json.loads(self.answers)
        return {}
    
    def set_answers(self, answers_dict):
        """Set user's answers"""
        self.answers = json.dumps(answers_dict)
    
    def to_dict(self):
        """Convert quiz attempt to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'lesson_id': self.lesson_id,
            'score': self.score,
            'total_questions': self.total_questions,
            'correct_answers': self.correct_answers,
            'time_spent': self.time_spent,
            'answers': self.get_answers(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }

class LearningState(db.Model):
    """Learning state model for adaptive learning algorithm"""
    __tablename__ = 'learning_states'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    completed_lessons = db.Column(db.Text)  # JSON string of completed lesson IDs
    current_subject = db.Column(db.String(50))
    mastery_scores = db.Column(db.Text)  # JSON string of lesson_id: mastery_score
    learning_velocity = db.Column(db.Float, default=1.0)  # lessons per session
    contextual_weights = db.Column(db.Text)  # JSON string for bandit algorithm
    last_recommendation = db.Column(db.String(50))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_completed_lessons(self):
        """Get list of completed lesson IDs"""
        if self.completed_lessons:
            return json.loads(self.completed_lessons)
        return []
    
    def set_completed_lessons(self, lessons_list):
        """Set completed lesson IDs"""
        self.completed_lessons = json.dumps(lessons_list)
    
    def get_mastery_scores(self):
        """Get dictionary of lesson mastery scores"""
        if self.mastery_scores:
            return json.loads(self.mastery_scores)
        return {}
    
    def set_mastery_scores(self, scores_dict):
        """Set lesson mastery scores"""
        self.mastery_scores = json.dumps(scores_dict)
    
    def get_contextual_weights(self):
        """Get contextual bandit weights"""
        if self.contextual_weights:
            return json.loads(self.contextual_weights)
        return {}
    
    def set_contextual_weights(self, weights_dict):
        """Set contextual bandit weights"""
        self.contextual_weights = json.dumps(weights_dict)
    
    def add_completed_lesson(self, lesson_id, score):
        """Add a completed lesson and update mastery"""
        completed = self.get_completed_lessons()
        if lesson_id not in completed:
            completed.append(lesson_id)
            self.set_completed_lessons(completed)
        
        mastery = self.get_mastery_scores()
        mastery[lesson_id] = score
        self.set_mastery_scores(mastery)
        
        self.updated_at = datetime.utcnow()
    
    def to_dict(self):
        """Convert learning state to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'completed_lessons': self.get_completed_lessons(),
            'current_subject': self.current_subject,
            'mastery_scores': self.get_mastery_scores(),
            'learning_velocity': self.learning_velocity,
            'contextual_weights': self.get_contextual_weights(),
            'last_recommendation': self.last_recommendation,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }