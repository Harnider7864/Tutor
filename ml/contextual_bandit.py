import numpy as np
from typing import List, Dict, Tuple, Optional
import json
from datetime import datetime

class ContextualBandit:
    """
    Contextual Bandit algorithm for adaptive topic selection.
    Uses LinUCB (Linear Upper Confidence Bound) for exploration vs exploitation.
    """
    
    def __init__(self, alpha: float = 1.0, context_dim: int = 5):
        """
        Initialize the contextual bandit.
        
        Args:
            alpha: Exploration parameter (higher = more exploration)
            context_dim: Dimension of context vector
        """
        self.alpha = alpha
        self.context_dim = context_dim
        self.arms = {}  # Dictionary to store arm information
        
    def add_arm(self, arm_id: str, features: List[float] = None):
        """
        Add a new arm (topic) to the bandit.
        
        Args:
            arm_id: Unique identifier for the arm (lesson ID)
            features: Optional features for the arm
        """
        if arm_id not in self.arms:
            # Initialize matrices for LinUCB
            self.arms[arm_id] = {
                'A': np.eye(self.context_dim),  # Identity matrix
                'b': np.zeros(self.context_dim),  # Zero vector
                'features': features or [1.0] * self.context_dim
            }
    
    def get_context_vector(self, user_state: Dict) -> np.ndarray:
        """
        Create context vector from user state.
        
        Args:
            user_state: Dictionary containing user's learning state
            
        Returns:
            Context vector as numpy array
        """
        # Extract relevant features for context
        mastery_scores = user_state.get('mastery_scores', {})
        completed_lessons = user_state.get('completed_lessons', [])
        learning_velocity = user_state.get('learning_velocity', 1.0)
        
        # Calculate derived features
        avg_mastery = np.mean(list(mastery_scores.values())) if mastery_scores else 0.5
        completion_rate = len(completed_lessons) / max(1, user_state.get('total_available', 1))
        recent_performance = self._get_recent_performance(user_state)
        time_since_last_lesson = user_state.get('time_since_last', 0) / 3600  # hours
        
        # Create normalized context vector
        context = np.array([
            avg_mastery,                    # Overall mastery level
            completion_rate,               # Progress through curriculum
            recent_performance,            # Recent quiz performance
            learning_velocity,             # Learning speed
            min(time_since_last_lesson, 24) / 24  # Time decay (capped at 24h)
        ])
        
        return context
    
    def _get_recent_performance(self, user_state: Dict, window: int = 3) -> float:
        """Get average performance over recent attempts"""
        recent_attempts = user_state.get('recent_attempts', [])
        if not recent_attempts:
            return 0.5
        
        recent_scores = [attempt.get('score', 50) for attempt in recent_attempts[-window:]]
        return np.mean(recent_scores) / 100.0  # Normalize to 0-1
    
    def select_arm(self, context: np.ndarray, available_arms: List[str]) -> str:
        """
        Select the best arm using LinUCB algorithm.
        
        Args:
            context: Context vector
            available_arms: List of available arm IDs
            
        Returns:
            Selected arm ID
        """
        if not available_arms:
            return None
        
        best_arm = None
        best_score = -float('inf')
        
        for arm_id in available_arms:
            if arm_id not in self.arms:
                self.add_arm(arm_id)
            
            arm = self.arms[arm_id]
            A_inv = np.linalg.inv(arm['A'])
            theta = A_inv @ arm['b']
            
            # Calculate upper confidence bound
            mean_reward = context.T @ theta
            confidence = self.alpha * np.sqrt(context.T @ A_inv @ context)
            ucb_score = mean_reward + confidence
            
            if ucb_score > best_score:
                best_score = ucb_score
                best_arm = arm_id
        
        return best_arm
    
    def update_arm(self, arm_id: str, context: np.ndarray, reward: float):
        """
        Update arm parameters with observed reward.
        
        Args:
            arm_id: ID of the selected arm
            context: Context vector used for selection
            reward: Observed reward (0-1 scale)
        """
        if arm_id not in self.arms:
            self.add_arm(arm_id)
        
        arm = self.arms[arm_id]
        
        # Update LinUCB matrices
        arm['A'] += np.outer(context, context)
        arm['b'] += reward * context
    
    def get_arm_statistics(self, arm_id: str) -> Dict:
        """Get statistics for a specific arm"""
        if arm_id not in self.arms:
            return {}
        
        arm = self.arms[arm_id]
        A_inv = np.linalg.inv(arm['A'])
        theta = A_inv @ arm['b']
        
        return {
            'arm_id': arm_id,
            'theta': theta.tolist(),
            'confidence': np.trace(A_inv),
            'total_pulls': np.trace(arm['A']) - self.context_dim
        }
    
    def to_dict(self) -> Dict:
        """Convert bandit state to dictionary for storage"""
        arms_data = {}
        for arm_id, arm in self.arms.items():
            arms_data[arm_id] = {
                'A': arm['A'].tolist(),
                'b': arm['b'].tolist(),
                'features': arm['features']
            }
        
        return {
            'alpha': self.alpha,
            'context_dim': self.context_dim,
            'arms': arms_data
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        """Create bandit from dictionary"""
        bandit = cls(alpha=data['alpha'], context_dim=data['context_dim'])
        
        for arm_id, arm_data in data['arms'].items():
            bandit.arms[arm_id] = {
                'A': np.array(arm_data['A']),
                'b': np.array(arm_data['b']),
                'features': arm_data['features']
            }
        
        return bandit

class RuleBasedRecommender:
    """
    Rule-based fallback recommender for when ML is not suitable.
    Uses simple heuristics based on performance and dependencies.
    """
    
    def __init__(self):
        self.rules = {
            'repeat_threshold': 60,      # Score below which to repeat
            'advance_threshold': 80,     # Score above which to advance
            'mastery_threshold': 85,     # Score for mastery
            'max_repeats': 3            # Maximum times to repeat a topic
        }
    
    def recommend_topic(self, user_state: Dict, available_topics: List[Dict]) -> Optional[str]:
        """
        Recommend next topic using rule-based logic.
        
        Args:
            user_state: User's learning state
            available_topics: List of available topic dictionaries
            
        Returns:
            Recommended topic ID or None
        """
        mastery_scores = user_state.get('mastery_scores', {})
        completed_lessons = user_state.get('completed_lessons', [])
        recent_attempts = user_state.get('recent_attempts', [])
        
        # Rule 1: Check for topics that need repetition
        if recent_attempts:
            last_attempt = recent_attempts[-1]
            last_score = last_attempt.get('score', 0)
            last_topic = last_attempt.get('lesson_id')
            repeat_count = self._count_repeats(recent_attempts, last_topic)
            
            if (last_score < self.rules['repeat_threshold'] and 
                repeat_count < self.rules['max_repeats']):
                return last_topic
        
        # Rule 2: Find next topic based on dependencies
        for topic in available_topics:
            topic_id = topic['id']
            
            # Skip if already mastered
            if mastery_scores.get(topic_id, 0) >= self.rules['mastery_threshold']:
                continue
            
            # Check if dependencies are met
            dependencies = topic.get('dependencies', [])
            if self._dependencies_met(dependencies, mastery_scores):
                return topic_id
        
        # Rule 3: Return easiest available topic
        available_topics.sort(key=lambda x: x.get('difficulty_level', 1))
        for topic in available_topics:
            if topic['id'] not in completed_lessons:
                return topic['id']
        
        return None
    
    def _count_repeats(self, attempts: List[Dict], topic_id: str) -> int:
        """Count how many times a topic has been repeated recently"""
        count = 0
        for attempt in reversed(attempts):
            if attempt.get('lesson_id') == topic_id:
                count += 1
            else:
                break
        return count
    
    def _dependencies_met(self, dependencies: List[str], mastery_scores: Dict) -> bool:
        """Check if all dependencies are satisfied"""
        for dep in dependencies:
            if mastery_scores.get(dep, 0) < self.rules['advance_threshold']:
                return False
        return True