from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
import sys
import os

# Add the parent directory to the path to import ML modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import db, User, Lesson, Question, QuizAttempt, LearningState
from ml.agent import AdaptiveLearningAgent

api_bp = Blueprint('api', __name__)

# Initialize the adaptive learning agent
learning_agent = AdaptiveLearningAgent(use_ml=True, alpha=1.0)

@api_bp.route('/lessons', methods=['GET'])
@jwt_required()
def get_lessons():
    """Get all available lessons for the user"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get query parameters
        subject = request.args.get('subject')
        language = request.args.get('language', user.preferred_language)
        
        # Build query
        query = Lesson.query
        if subject:
            query = query.filter_by(subject=subject)
        
        lessons = query.all()
        
        # Convert to dictionaries with user's preferred language
        lessons_data = [lesson.to_dict(language) for lesson in lessons]
        
        return jsonify({
            'lessons': lessons_data,
            'total': len(lessons_data),
            'language': language
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get lessons error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/lessons/<lesson_id>', methods=['GET'])
@jwt_required()
def get_lesson(lesson_id):
    """Get a specific lesson by ID"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        lesson = Lesson.query.get(lesson_id)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        language = request.args.get('language', user.preferred_language)
        
        # Check if user meets dependencies
        learning_state = LearningState.query.filter_by(user_id=user_id).first()
        if learning_state:
            mastery_scores = learning_state.get_mastery_scores()
            dependencies = lesson.get_dependencies()
            
            for dep in dependencies:
                if mastery_scores.get(dep, 0) < 70:
                    return jsonify({
                        'error': 'Prerequisites not met',
                        'missing_dependency': dep
                    }), 403
        
        return jsonify({
            'lesson': lesson.to_dict(language)
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get lesson error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/lessons/<lesson_id>/questions', methods=['GET'])
@jwt_required()
def get_lesson_questions(lesson_id):
    """Get quiz questions for a specific lesson"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        lesson = Lesson.query.get(lesson_id)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        language = request.args.get('language', user.preferred_language)
        
        questions = Question.query.filter_by(lesson_id=lesson_id).all()
        questions_data = [q.to_dict(language) for q in questions]
        
        # Remove correct answers from the response
        for q in questions_data:
            q.pop('correct_answer', None)
        
        return jsonify({
            'questions': questions_data,
            'total': len(questions_data),
            'lesson_id': lesson_id
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get questions error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/quiz/submit', methods=['POST'])
@jwt_required()
def submit_quiz():
    """Submit quiz answers and get results"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        lesson_id = data.get('lesson_id')
        answers = data.get('answers', {})  # Dict of question_id: answer
        time_spent = data.get('time_spent', 0)  # seconds
        
        if not lesson_id:
            return jsonify({'error': 'Lesson ID is required'}), 400
        
        lesson = Lesson.query.get(lesson_id)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        # Get questions for this lesson
        questions = Question.query.filter_by(lesson_id=lesson_id).all()
        if not questions:
            return jsonify({'error': 'No questions found for this lesson'}), 404
        
        # Calculate score
        total_questions = len(questions)
        correct_answers = 0
        question_results = []
        
        for question in questions:
            user_answer = answers.get(str(question.id))
            is_correct = user_answer == question.correct_answer
            if is_correct:
                correct_answers += 1
            
            question_results.append({
                'question_id': question.id,
                'user_answer': user_answer,
                'correct_answer': question.correct_answer,
                'is_correct': is_correct,
                'explanation': getattr(question, f'explanation_{user.preferred_language}', 
                                    question.explanation_en)
            })
        
        score = (correct_answers / total_questions) * 100
        
        # Save quiz attempt
        quiz_attempt = QuizAttempt(
            user_id=user_id,
            lesson_id=lesson_id,
            score=score,
            total_questions=total_questions,
            correct_answers=correct_answers,
            time_spent=time_spent
        )
        quiz_attempt.set_answers(answers)
        
        db.session.add(quiz_attempt)
        
        # Update learning state
        learning_state = LearningState.query.filter_by(user_id=user_id).first()
        if not learning_state:
            learning_state = LearningState(user_id=user_id)
            db.session.add(learning_state)
        
        learning_state.add_completed_lesson(lesson_id, score)
        
        db.session.commit()
        
        # Update ML agent with reward
        user_state = learning_state.to_dict()
        user_state['recent_attempts'] = [qa.to_dict() for qa in 
                                       QuizAttempt.query.filter_by(user_id=user_id)
                                       .order_by(QuizAttempt.completed_at.desc()).limit(10).all()]
        
        quiz_result = {
            'score': score,
            'time_spent': time_spent,
            'expected_time': lesson.estimated_duration * 60
        }
        
        learning_agent.update_reward(user_id, user_state, lesson_id, quiz_result)
        
        return jsonify({
            'quiz_result': {
                'score': score,
                'correct_answers': correct_answers,
                'total_questions': total_questions,
                'time_spent': time_spent,
                'percentage': round(score, 1),
                'passed': score >= 60
            },
            'question_results': question_results,
            'feedback': _generate_feedback(score, user.preferred_language)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Submit quiz error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/recommendations/next-topic', methods=['GET'])
@jwt_required()
def get_next_topic():
    """Get next recommended topic using ML algorithm"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get user's learning state
        learning_state = LearningState.query.filter_by(user_id=user_id).first()
        if not learning_state:
            learning_state = LearningState(user_id=user_id)
            db.session.add(learning_state)
            db.session.commit()
        
        # Prepare user state for ML algorithm
        user_state = learning_state.to_dict()
        
        # Add recent quiz attempts
        recent_attempts = QuizAttempt.query.filter_by(user_id=user_id)\
                                          .order_by(QuizAttempt.completed_at.desc())\
                                          .limit(10).all()
        user_state['recent_attempts'] = [qa.to_dict() for qa in recent_attempts]
        
        # Get available topics
        available_lessons = Lesson.query.all()
        available_topics = [lesson.to_dict() for lesson in available_lessons]
        user_state['total_available'] = len(available_topics)
        
        # Get recommendation from ML agent
        recommended_topic_id = learning_agent.select_next_topic(
            user_id, user_state, available_topics
        )
        
        if not recommended_topic_id:
            return jsonify({
                'message': 'No recommendations available',
                'recommended_topic': None
            }), 200
        
        # Get recommended lesson details
        recommended_lesson = Lesson.query.get(recommended_topic_id)
        if not recommended_lesson:
            return jsonify({'error': 'Recommended lesson not found'}), 404
        
        # Update last recommendation
        learning_state.last_recommendation = recommended_topic_id
        db.session.commit()
        
        # Get learning analytics
        analytics = learning_agent.get_learning_analytics(user_state)
        
        return jsonify({
            'recommended_topic': recommended_lesson.to_dict(user.preferred_language),
            'reason': _generate_recommendation_reason(user_state, recommended_topic_id, 
                                                    user.preferred_language),
            'analytics': analytics
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Next topic error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/progress', methods=['GET'])
@jwt_required()
def get_progress():
    """Get user's learning progress and statistics"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get learning state
        learning_state = LearningState.query.filter_by(user_id=user_id).first()
        if not learning_state:
            return jsonify({
                'progress': {
                    'completed_lessons': [],
                    'mastery_scores': {},
                    'total_completed': 0,
                    'average_score': 0
                }
            }), 200
        
        # Get recent quiz attempts
        recent_attempts = QuizAttempt.query.filter_by(user_id=user_id)\
                                          .order_by(QuizAttempt.completed_at.desc())\
                                          .limit(20).all()
        
        # Prepare user state for analytics
        user_state = learning_state.to_dict()
        user_state['recent_attempts'] = [qa.to_dict() for qa in recent_attempts]
        
        # Get analytics from ML agent
        analytics = learning_agent.get_learning_analytics(user_state)
        
        # Get all lessons for progress calculation
        total_lessons = Lesson.query.count()
        
        progress_data = {
            'learning_state': learning_state.to_dict(),
            'recent_attempts': [qa.to_dict() for qa in recent_attempts[:5]],
            'analytics': analytics,
            'total_lessons_available': total_lessons,
            'completion_percentage': (len(learning_state.get_completed_lessons()) / 
                                    max(1, total_lessons)) * 100
        }
        
        return jsonify({
            'progress': progress_data
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get progress error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/subjects', methods=['GET'])
@jwt_required()
def get_subjects():
    """Get available subjects"""
    try:
        # Get unique subjects from lessons
        subjects = db.session.query(Lesson.subject).distinct().all()
        subjects_list = [subject[0] for subject in subjects]
        
        return jsonify({
            'subjects': subjects_list
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get subjects error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

def _generate_feedback(score, language='en'):
    """Generate feedback message based on quiz score"""
    feedback_messages = {
        'en': {
            'excellent': "Excellent work! You've mastered this topic.",
            'good': "Good job! You're making great progress.",
            'average': "Keep practicing! You're getting there.",
            'poor': "Don't worry, practice makes perfect. Try reviewing the lesson again."
        },
        'hi': {
            'excellent': "बहुत बढ़िया! आपने इस विषय में महारत हासिल कर ली है।",
            'good': "अच्छा काम! आप बहुत अच्छी प्रगति कर रहे हैं।",
            'average': "अभ्यास जारी रखें! आप सही रास्ते पर हैं।",
            'poor': "चिंता न करें, अभ्यास से सब कुछ संभव है। पाठ को दोबारा पढ़ने की कोशिश करें।"
        }
    }
    
    messages = feedback_messages.get(language, feedback_messages['en'])
    
    if score >= 90:
        return messages['excellent']
    elif score >= 75:
        return messages['good']
    elif score >= 60:
        return messages['average']
    else:
        return messages['poor']

def _generate_recommendation_reason(user_state, topic_id, language='en'):
    """Generate explanation for why this topic was recommended"""
    reasons = {
        'en': {
            'dependency': "This topic builds on what you've already learned.",
            'difficulty': "This topic matches your current skill level.",
            'improvement': "This topic will help improve your weak areas.",
            'progression': "This is the next logical step in your learning journey.",
            'review': "It's time to review this topic to strengthen your understanding."
        },
        'hi': {
            'dependency': "यह विषय आपके पहले सीखे गए विषयों पर आधारित है।",
            'difficulty': "यह विषय आपके वर्तमान स्किल लेवल के अनुकूल है।",
            'improvement': "यह विषय आपके कमजोर क्षेत्रों को सुधारने में मदद करेगा।",
            'progression': "यह आपकी सीखने की यात्रा का अगला तार्किक कदम है।",
            'review': "इस विषय की समीक्षा करने का समय है ताकि आपकी समझ मजबूत हो सके।"
        }
    }
    
    messages = reasons.get(language, reasons['en'])
    
    # Simple logic to determine reason
    mastery_scores = user_state.get('mastery_scores', {})
    if topic_id in mastery_scores:
        score = mastery_scores[topic_id]
        if score < 80:
            return messages['review']
    
    return messages['progression']