import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import json

from .contextual_bandit import ContextualBandit, RuleBasedRecommender

class AdaptiveLearningAgent:
    """
    Main adaptive learning agent that decides which topic to recommend next.
    Combines contextual bandit ML approach with rule-based fallback.
    """
    
    def __init__(self, use_ml: bool = True, alpha: float = 1.0):
        """
        Initialize the adaptive learning agent.
        
        Args:
            use_ml: Whether to use ML algorithm or fall back to rules
            alpha: Exploration parameter for contextual bandit
        """
        self.use_ml = use_ml
        self.bandit = ContextualBandit(alpha=alpha) if use_ml else None
        self.rule_recommender = RuleBasedRecommender()
        self.min_attempts_for_ml = 5  # Minimum attempts before using ML
        
    def select_next_topic(self, user_id: int, user_state: Dict, 
                         available_topics: List[Dict]) -> Optional[str]:
        """
        Select the next topic for the user based on their learning state.
        
        Args:
            user_id: User identifier
            user_state: Dictionary containing user's learning state
            available_topics: List of available topic dictionaries
            
        Returns:
            Recommended topic ID or None if no suitable topic found
        """
        if not available_topics:
            return None
        
        # Get list of topic IDs that user can access (dependencies met)
        accessible_topics = self._filter_accessible_topics(user_state, available_topics)
        
        if not accessible_topics:
            return None
        
        # Decide whether to use ML or rule-based approach
        total_attempts = len(user_state.get('recent_attempts', []))
        
        if self.use_ml and total_attempts >= self.min_attempts_for_ml:
            return self._ml_recommendation(user_state, accessible_topics)
        else:
            return self._rule_based_recommendation(user_state, accessible_topics)
    
    def _filter_accessible_topics(self, user_state: Dict, 
                                available_topics: List[Dict]) -> List[str]:
        """
        Filter topics based on dependency requirements.
        
        Args:
            user_state: User's learning state
            available_topics: All available topics
            
        Returns:
            List of accessible topic IDs
        """
        mastery_scores = user_state.get('mastery_scores', {})
        accessible = []
        
        for topic in available_topics:
            topic_id = topic['id']
            dependencies = topic.get('dependencies', [])
            
            # Check if all dependencies are satisfied
            deps_met = True
            for dep in dependencies:
                if mastery_scores.get(dep, 0) < 70:  # 70% mastery required
                    deps_met = False
                    break
            
            if deps_met:
                accessible.append(topic_id)
        
        return accessible
    
    def _ml_recommendation(self, user_state: Dict, 
                          accessible_topics: List[str]) -> Optional[str]:
        """
        Get recommendation using contextual bandit ML algorithm.
        
        Args:
            user_state: User's learning state
            accessible_topics: List of accessible topic IDs
            
        Returns:
            Recommended topic ID
        """
        if not self.bandit:
            return self._rule_based_recommendation(user_state, accessible_topics)
        
        # Create context vector
        context = self.bandit.get_context_vector(user_state)
        
        # Add all accessible topics as arms if not already present
        for topic_id in accessible_topics:
            self.bandit.add_arm(topic_id)
        
        # Select best arm using contextual bandit
        selected_topic = self.bandit.select_arm(context, accessible_topics)
        
        return selected_topic
    
    def _rule_based_recommendation(self, user_state: Dict, 
                                 accessible_topics: List[str]) -> Optional[str]:
        """
        Get recommendation using rule-based logic.
        
        Args:
            user_state: User's learning state
            accessible_topics: List of accessible topic IDs
            
        Returns:
            Recommended topic ID
        """
        # Convert topic IDs to topic dictionaries for rule recommender
        topic_dicts = [{'id': tid} for tid in accessible_topics]
        
        return self.rule_recommender.recommend_topic(user_state, topic_dicts)
    
    def update_reward(self, user_id: int, user_state: Dict, 
                     topic_id: str, quiz_result: Dict):
        """
        Update the learning algorithm with quiz results.
        
        Args:
            user_id: User identifier
            user_state: User's learning state
            topic_id: Topic that was completed
            quiz_result: Dictionary containing quiz results
        """
        if not self.use_ml or not self.bandit:
            return
        
        # Calculate reward based on multiple factors
        reward = self._calculate_reward(quiz_result, user_state)
        
        # Get context vector that was used for recommendation
        context = self.bandit.get_context_vector(user_state)
        
        # Update bandit with observed reward
        self.bandit.update_arm(topic_id, context, reward)
    
    def _calculate_reward(self, quiz_result: Dict, user_state: Dict) -> float:
        """
        Calculate reward signal from quiz results and learning state.
        
        Args:
            quiz_result: Quiz results dictionary
            user_state: User's learning state
            
        Returns:
            Reward value between 0 and 1
        """
        score = quiz_result.get('score', 0) / 100.0  # Normalize to 0-1
        time_spent = quiz_result.get('time_spent', 0)  # seconds
        expected_time = quiz_result.get('expected_time', 900)  # 15 minutes default
        
        # Score component (70% weight)
        score_reward = score * 0.7
        
        # Time efficiency component (20% weight)
        time_ratio = min(time_spent / expected_time, 2.0)  # Cap at 2x expected time
        time_reward = max(0, (2.0 - time_ratio) / 2.0) * 0.2
        
        # Engagement component (10% weight)
        engagement_reward = min(time_spent / 300, 1.0) * 0.1  # 5 minutes for full engagement
        
        total_reward = score_reward + time_reward + engagement_reward
        
        # Apply bonus for high performance
        if score >= 0.9:
            total_reward *= 1.1  # 10% bonus for excellent performance
        elif score < 0.6:
            total_reward *= 0.8  # 20% penalty for poor performance
        
        return min(total_reward, 1.0)  # Cap at 1.0
    
    def get_learning_analytics(self, user_state: Dict) -> Dict:
        """
        Generate learning analytics and insights for the user.
        
        Args:
            user_state: User's learning state
            
        Returns:
            Dictionary containing analytics and recommendations
        """
        mastery_scores = user_state.get('mastery_scores', {})
        completed_lessons = user_state.get('completed_lessons', [])
        recent_attempts = user_state.get('recent_attempts', [])
        
        analytics = {
            'total_completed': len(completed_lessons),
            'average_mastery': np.mean(list(mastery_scores.values())) if mastery_scores else 0,
            'learning_streak': self._calculate_streak(recent_attempts),
            'weak_areas': self._identify_weak_areas(mastery_scores),
            'strong_areas': self._identify_strong_areas(mastery_scores),
            'recommended_study_time': self._estimate_study_time(user_state),
            'progress_trend': self._calculate_progress_trend(recent_attempts)
        }
        
        if self.use_ml and self.bandit:
            # Add ML-specific analytics
            analytics['ml_confidence'] = self._calculate_ml_confidence(user_state)
            analytics['exploration_rate'] = self._calculate_exploration_rate()
        
        return analytics
    
    def _calculate_streak(self, recent_attempts: List[Dict]) -> int:
        """Calculate current learning streak (consecutive days with activity)"""
        if not recent_attempts:
            return 0
        
        streak = 0
        current_date = datetime.now().date()
        
        for attempt in reversed(recent_attempts):
            attempt_date = datetime.fromisoformat(attempt['completed_at']).date()
            
            if attempt_date == current_date:
                streak += 1
                current_date -= timedelta(days=1)
            else:
                break
        
        return streak
    
    def _identify_weak_areas(self, mastery_scores: Dict, threshold: float = 0.7) -> List[str]:
        """Identify topics where user is struggling"""
        return [topic for topic, score in mastery_scores.items() if score < threshold * 100]
    
    def _identify_strong_areas(self, mastery_scores: Dict, threshold: float = 0.85) -> List[str]:
        """Identify topics where user excels"""
        return [topic for topic, score in mastery_scores.items() if score >= threshold * 100]
    
    def _estimate_study_time(self, user_state: Dict) -> int:
        """Estimate recommended daily study time in minutes"""
        learning_velocity = user_state.get('learning_velocity', 1.0)
        recent_performance = self._get_recent_average_score(user_state)
        
        base_time = 30  # 30 minutes base
        
        # Adjust based on learning velocity
        if learning_velocity < 0.5:
            base_time += 15  # Add 15 minutes for slower learners
        elif learning_velocity > 1.5:
            base_time -= 10  # Reduce 10 minutes for fast learners
        
        # Adjust based on recent performance
        if recent_performance < 60:
            base_time += 10  # Add 10 minutes for struggling students
        
        return max(15, min(base_time, 60))  # Cap between 15-60 minutes
    
    def _calculate_progress_trend(self, recent_attempts: List[Dict], window: int = 5) -> str:
        """Calculate whether user's performance is improving, declining, or stable"""
        if len(recent_attempts) < window:
            return "insufficient_data"
        
        recent_scores = [attempt.get('score', 0) for attempt in recent_attempts[-window:]]
        
        # Calculate trend using linear regression
        x = np.arange(len(recent_scores))
        slope = np.polyfit(x, recent_scores, 1)[0]
        
        if slope > 2:
            return "improving"
        elif slope < -2:
            return "declining"
        else:
            return "stable"
    
    def _get_recent_average_score(self, user_state: Dict, window: int = 5) -> float:
        """Get average score over recent attempts"""
        recent_attempts = user_state.get('recent_attempts', [])
        if not recent_attempts:
            return 0
        
        recent_scores = [attempt.get('score', 0) for attempt in recent_attempts[-window:]]
        return np.mean(recent_scores)
    
    def _calculate_ml_confidence(self, user_state: Dict) -> float:
        """Calculate confidence in ML recommendations"""
        if not self.bandit:
            return 0.0
        
        total_arms = len(self.bandit.arms)
        if total_arms == 0:
            return 0.0
        
        # Calculate average confidence across all arms
        total_confidence = 0
        for arm_id in self.bandit.arms:
            stats = self.bandit.get_arm_statistics(arm_id)
            total_confidence += stats.get('confidence', 0)
        
        return min(total_confidence / total_arms, 1.0)
    
    def _calculate_exploration_rate(self) -> float:
        """Calculate current exploration vs exploitation rate"""
        if not self.bandit:
            return 0.0
        
        return min(self.bandit.alpha / 2.0, 1.0)  # Normalize alpha for display
    
    def save_state(self) -> Dict:
        """Save agent state for persistence"""
        state = {
            'use_ml': self.use_ml,
            'min_attempts_for_ml': self.min_attempts_for_ml,
            'bandit_state': self.bandit.to_dict() if self.bandit else None
        }
        return state
    
    def load_state(self, state: Dict):
        """Load agent state from persistence"""
        self.use_ml = state.get('use_ml', True)
        self.min_attempts_for_ml = state.get('min_attempts_for_ml', 5)
        
        if self.use_ml and state.get('bandit_state'):
            self.bandit = ContextualBandit.from_dict(state['bandit_state'])
        else:
            self.bandit = ContextualBandit() if self.use_ml else None