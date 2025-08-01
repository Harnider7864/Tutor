# 🧠 AI Tutor for Rural Students

A Curriculum-Specific Adaptive Learning Platform with Multilingual Support

## 🎯 Project Overview

This web platform delivers personalized, curriculum-aligned education to rural students in English and Hindi. The system uses adaptive learning algorithms to decide which topic to show next based on each student's learning progress and quiz performance.

## ✨ Key Features

- **🔐 User Authentication**: Student login/registration and profile management
- **🌐 Multilingual Support**: Content delivery in English & Hindi with TTS
- **🤖 Adaptive Learning**: AI-powered topic sequencing using Contextual Bandit algorithms
- **🔊 Text-to-Speech**: Audio playback of lessons using ResponsiveVoice.js
- **📱 Offline-First**: Cache content locally and sync when online
- **📚 Curriculum-Aligned**: Structured lessons with dependencies and quizzes

## 🏗️ Tech Stack

### Frontend
- **React.js** with modern hooks and context
- **TailwindCSS** for responsive, mobile-first design
- **Service Workers** for offline functionality
- **IndexedDB** for local data storage
- **ResponsiveVoice.js** for text-to-speech

### Backend
- **Flask** (Python) REST API
- **SQLite** database with SQLAlchemy ORM
- **JWT** authentication
- **CORS** support for cross-origin requests

### Machine Learning
- **Contextual Bandit** algorithm for adaptive topic selection
- **Rule-based fallback** for performance-based recommendations
- **NumPy/Scikit-learn** for ML computations

## 📁 Project Structure

```
ai-tutor/
├── backend/                 # Flask API server
│   ├── app.py              # Main Flask application
│   ├── models.py           # Database models
│   ├── auth.py             # Authentication routes
│   ├── api.py              # API endpoints
│   └── requirements.txt    # Python dependencies
├── frontend/               # React application
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API and offline services
│   │   ├── utils/          # Utility functions
│   │   └── App.js          # Main App component
│   ├── public/
│   │   └── sw.js           # Service Worker
│   └── package.json        # Node.js dependencies
├── ml/                     # Machine Learning components
│   ├── agent.py            # Adaptive learning agent
│   ├── contextual_bandit.py # RL algorithm implementation
│   └── utils.py            # ML utility functions
├── data/                   # Curriculum and static data
│   ├── curriculum.json     # Structured lesson content
│   └── database.db         # SQLite database
├── docs/                   # Documentation
│   └── research.pdf        # Research methodology and analysis
└── deployment/             # Deployment configuration
    ├── Dockerfile
    ├── docker-compose.yml
    └── render.yaml
```

## 🚀 Quick Start

### Prerequisites
- Node.js 16+ and npm
- Python 3.8+
- Git

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd ai-tutor
```

2. **Set up the backend**
```bash
cd backend
pip install -r requirements.txt
python app.py
```

3. **Set up the frontend**
```bash
cd frontend
npm install
npm start
```

4. **Access the application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000

## 🎓 How It Works

### Adaptive Learning Algorithm

The system uses a **Contextual Bandit** approach to select the next topic:

1. **Context**: Student's past performance, current mastery level, time spent
2. **Actions**: Available topics based on dependencies
3. **Reward**: Quiz score (0-100) and engagement metrics
4. **Policy**: LinUCB or Thompson Sampling for exploration vs exploitation

### Rule-Based Fallback
- Score < 60% → Repeat current topic
- Score 60-80% → Move to similar difficulty level
- Score > 80% → Advance to next topic in sequence

### Offline-First Architecture

1. **Caching**: Lessons and quizzes cached in IndexedDB
2. **Sync**: Background sync when connection restored
3. **Progressive**: Works fully offline after initial load

## 🌐 Multilingual Support

All content is available in:
- **English** (en): Default language
- **हिंदी** (hi): Complete Hindi translation

### Adding New Languages

1. Update `curriculum.json` with new language keys
2. Add language option in frontend settings
3. Configure TTS voice for the new language

## 📚 Curriculum Management

### Adding New Lessons

Edit `data/curriculum.json`:

```json
{
  "subjects": {
    "math": {
      "topics": [
        {
          "id": "new_topic",
          "title_en": "Topic Title",
          "title_hi": "विषय शीर्षक",
          "content_en": "Lesson content...",
          "content_hi": "पाठ सामग्री...",
          "dependencies": ["prerequisite_topic"],
          "questions": [...]
        }
      ]
    }
  }
}
```

### Topic Dependencies

Topics can have prerequisites that must be completed first:
- Fractions → Operations → Algebra
- Basic Grammar → Sentence Formation → Essay Writing

## 🔊 Text-to-Speech Implementation

Uses ResponsiveVoice.js for browser-based TTS:
- **English**: US English voice
- **Hindi**: Hindi voice with proper pronunciation
- **Controls**: Play, pause, speed adjustment

## 📊 Progress Tracking

### Student Metrics
- **Completion Rate**: Topics completed vs available
- **Average Score**: Quiz performance across topics
- **Learning Velocity**: Topics completed per session
- **Engagement Time**: Time spent on lessons

### Adaptive Recommendations
- **Performance-Based**: Based on quiz scores
- **Time-Based**: Considers learning pace
- **Dependency-Aware**: Respects prerequisite topics

## 🚀 Deployment

### Local Development
```bash
docker-compose up
```

### Production (Render.com)
```bash
# Automatic deployment via GitHub integration
git push origin main
```

### Manual Deployment
```bash
# Build frontend
cd frontend && npm run build

# Deploy backend
cd backend && python app.py
```

## 🔬 Research Component

The platform generates research insights on:
- **Learning Patterns**: How students progress through topics
- **Algorithm Performance**: RL vs rule-based recommendations
- **Language Preferences**: Usage patterns for Hindi vs English
- **Rural Access**: Offline usage statistics and connectivity patterns

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit changes (`git commit -am 'Add new feature'`)
4. Push to branch (`git push origin feature/new-feature`)
5. Create a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **NCERT Curriculum**: Based on Indian national curriculum standards
- **Rural Education Research**: Informed by accessibility and connectivity studies
- **Open Source Libraries**: Built with community-driven tools and frameworks

---

**Built with ❤️ for rural education accessibility**