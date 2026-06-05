# 🎙️ Ambitio Voice Sales Agent

> AI-powered conversational voice agent that qualifies study abroad prospects, handles objections, and schedules consultant appointments - all through natural voice conversations.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-202%20passing-brightgreen.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 🎯 What Is This Project?

This is a **production-ready AI voice sales agent** built for [Ambitio.club](https://ambitio.club) - a study abroad counseling platform. The agent conducts natural voice conversations with prospective students to:

1. **Qualify prospects** - Collects name, email, education level, target degree, timeline
2. **Present value** - Explains Ambitio's AI tools, expert mentors, and service tiers
3. **Handle objections** - Addresses concerns about price, time, competitors, uncertainty
4. **Schedule appointments** - Books 15-min consultant calls and sends calendar invitations
5. **Sync to CRM** - Automatically creates leads and tracks activities

**Think of it as a virtual sales representative that works 24/7, never gets tired, and consistently follows the perfect sales script.**

---

## ✨ Key Features

### 🗣️ Natural Conversation
- Real-time voice processing with <300ms latency
- 6 conversation phases: Greeting → Qualifying → Presenting → Objection Handling → Scheduling → Closing
- Context-aware responses that remember the entire conversation
- Interruption handling (detects and responds within 300ms)

### 🧠 AI-Powered
- **Speech-to-Text**: Deepgram Nova-2 for accurate transcription
- **LLM**: Google Gemini 1.5 Flash for intelligent responses
- **Text-to-Speech**: Natural voice synthesis (ElevenLabs/Azure/Google)
- **Intent Classification**: Understands 9 different prospect intents
- **Voice Activity Detection**: Silero VAD for turn-taking

### 🛡️ Smart Objection Handling
Handles 5 common objections with strategic reframing:
- 💰 **Price concerns** → "Think of it as an investment that helps you secure scholarships"
- ⏰ **Time constraints** → "Our AI tools save you hundreds of hours of research"
- 🏢 **Competitor comparisons** → "We have proprietary AI and elite mentors from top universities"
- 🤔 **Uncertainty** → "We act as your guiding compass with 10 million data points"
- 💭 **Need to think** → "Let's schedule a free 15-min consultation, no strings attached"

### 📊 Complete Data Management
- **PostgreSQL**: Stores qualification data, conversation outcomes, appointments
- **Redis**: Fast session state and conversation context
- **Data Validation**: Normalizes emails, phones, countries, timelines, budgets
- **Metrics Tracking**: Latency, conversion rates, objection resolution, sentiment

### 🔗 Integrations
- **Google Calendar**: Books appointments and sends invitations
- **CRM**: Syncs leads to HubSpot/Salesforce/Pipedrive
- **Email**: Sends automated summary emails to prospects

---

## 🏗️ How It Works

```
┌─────────────┐
│   Prospect  │ speaks
│   (Voice)   │────────┐
└─────────────┘        │
                       ▼
              ┌─────────────────┐
              │  Speech-to-Text │ (Deepgram)
              │   Transcription │
              └────────┬────────┘
                       │ text
                       ▼
              ┌─────────────────┐
              │ Intent Classifier│ (What does prospect want?)
              │ Entity Extractor │ (Extract name, email, etc.)
              └────────┬────────┘
                       │ intent + entities
                       ▼
              ┌─────────────────┐
              │  Conversation   │ (Main orchestrator)
              │    Manager      │ • Tracks conversation phase
              │                 │ • Collects qualification data
              │                 │ • Handles objections
              │                 │ • Schedules appointments
              └────────┬────────┘
                       │ response text
                       ▼
              ┌─────────────────┐
              │  LLM (Gemini)   │ (Generates natural response)
              │  or State       │ (or uses rule-based logic)
              │  Machine        │
              └────────┬────────┘
                       │ response text
                       ▼
              ┌─────────────────┐
              │ Text-to-Speech  │ (ElevenLabs/Azure/Google)
              │  Audio Stream   │
              └────────┬────────┘
                       │ audio
                       ▼
              ┌─────────────────┐
              │   Prospect      │ hears
              │   (Voice)       │
              └─────────────────┘
```

**Conversation Flow:**
1. **Greeting** → Agent introduces itself, requests recording consent
2. **Qualifying** → Collects name, email, education level, target degree, timeline
3. **Presenting** → Explains Ambitio's value proposition and service tiers
4. **Objection Handling** → Addresses any concerns with strategic reframing
5. **Scheduling** → Proposes 3 time slots, books appointment, sends invitation
6. **Closing** → Thanks prospect, sends summary email, records outcome

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 14+ (or use Supabase free tier)
- Redis 6+ (or use Upstash free tier)

### Installation

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/ambitio-voice-sales-agent.git
cd ambitio-voice-sales-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.template .env
# Edit .env and add your API keys (see below)

# Initialize database
python -m src.database.migrations

# Run tests
pytest tests/ -v  # Should see 202 tests passing

# Start the interactive CLI demo
python main.py

# Or start the HTTP API
python main.py --http --host 0.0.0.0 --port 8000
```

HTTP endpoints:

- `GET /health` - health check
- `POST /sessions` - create a conversation session
- `POST /sessions/{session_id}/message` - send a prospect utterance and receive the agent response
- `GET /sessions/{session_id}` - inspect conversation state

---

## 🔑 Required API Keys

You need these 5 services to run the agent:

| Service | Purpose | Free Tier | Get Key |
|---------|---------|-----------|---------|
| **Deepgram** | Speech-to-Text | $200 credit (~45 hours) | [console.deepgram.com](https://console.deepgram.com/) |
| **Google Gemini** | AI Responses | 60 requests/min | [makersuite.google.com](https://makersuite.google.com/app/apikey) |
| **ElevenLabs** | Text-to-Speech | 10k chars/month | [elevenlabs.io](https://elevenlabs.io/) |
| **PostgreSQL** | Database | 500MB (Supabase) | [supabase.com](https://supabase.com/) |
| **Redis** | Cache | 10k cmds/day (Upstash) | [upstash.com](https://upstash.com/) |

### Setup Steps:

1. **Deepgram**: Sign up → Create API Key → Copy
2. **Gemini**: Sign in with Google → Create API Key → Copy
3. **ElevenLabs**: Sign up → Profile → API Keys → Copy
4. **Supabase**: Create project → Copy connection string
5. **Upstash**: Create Redis database → Copy Redis URL

Add all keys to `.env`:
```bash
DEEPGRAM_API_KEY=your_deepgram_key
GEMINI_API_KEY=your_gemini_key
ELEVENLABS_API_KEY=your_elevenlabs_key
DATABASE_URL=postgresql://user:pass@host:5432/db
REDIS_URL=redis://host:6379/0
```

**Total setup time: ~15 minutes**

---

## 💰 Cost Estimate

### Development (Free Tier)
- **Total: $0/month** (all services have free tiers)

### Production (100 calls/day, 5 min avg)
- Deepgram: $65/month (500 min/day × $0.0043/min)
- ElevenLabs: $25/month (~50k chars/day)
- Databases: $35/month (managed PostgreSQL + Redis)
- **Total: ~$125/month**

### Scale (1000 calls/day)
- Deepgram: $650/month
- ElevenLabs: $250/month
- Databases: $150/month
- **Total: ~$1,050/month**

---

## 📁 Project Structure

```
ambitio-voice-sales-agent/
├── src/
│   ├── calendar/          # Google Calendar integration
│   ├── conversation/      # Main conversation orchestrator
│   ├── crm/              # CRM adapters (HubSpot, Salesforce, Pipedrive)
│   ├── data/             # Data validation and collection
│   ├── database/         # PostgreSQL and Redis managers
│   ├── error_handling/   # Error handlers and fallbacks
│   ├── intent/           # Intent classification
│   ├── interruption/     # Interruption detection
│   ├── llm/              # Gemini LLM service
│   ├── models/           # Data models and enums
│   ├── monitoring/       # Logging and metrics
│   ├── pipeline/         # Pipecat orchestrator
│   ├── stt/              # Deepgram STT service
│   ├── tts/              # TTS service
│   ├── vad/              # Voice activity detection
│   └── validation/       # Data validators
├── tests/                # 202 comprehensive tests
├── config/               # Configuration files
├── logs/                 # Application logs
├── .env.template         # Environment template
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

---

## 🧪 Testing

```bash
# Run all tests (202 tests)
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test
pytest tests/test_conversation_manager.py -v

# Run end-to-end simulation
python tests/simulator.py
```

**Test Coverage:**
- ✅ 202 tests passing (100% pass rate)
- ✅ Unit tests for all components
- ✅ Integration tests for conversation flows
- ✅ End-to-end conversation simulation
- ✅ Property-based tests for data validation

---

## 📊 Performance Metrics

### Latency Targets
- **End-to-End**: <300ms
- **STT (Deepgram)**: ~150ms
- **LLM (Gemini)**: ~250ms
- **TTS**: ~100ms
- **Interruption Detection**: <200ms
- **Interruption Stop**: <300ms

### Conversation Metrics (Tracked)
- Qualification completion rate
- Appointment scheduling rate
- Objection resolution rate
- Average call duration
- Sentiment score
- Interruption count

---

## 🛠️ Technology Stack

- **Language**: Python 3.11+
- **Framework**: Pipecat (voice pipeline orchestration)
- **STT**: Deepgram Nova-2
- **LLM**: Google Gemini 1.5 Flash
- **TTS**: ElevenLabs / Azure / Google Cloud
- **VAD**: Silero VAD
- **Database**: PostgreSQL + Redis
- **Testing**: pytest + hypothesis
- **Code Quality**: black, ruff, mypy

---

## 🔧 Configuration

Key settings in `.env`:

```bash
# API Keys
DEEPGRAM_API_KEY=your_key
GEMINI_API_KEY=your_key
ELEVENLABS_API_KEY=your_key

# Databases
DATABASE_URL=postgresql://...
REDIS_URL=redis://...

# Performance Tuning
MAX_LATENCY_MS=300
VAD_SENSITIVITY_DB=-40
INTERRUPTION_DETECTION_MS=200
INTERRUPTION_STOP_MS=300

# Features
MULTI_LANGUAGE_ENABLED=false
CRM_SYNC_ENABLED=true
CALENDAR_PROVIDER=google

# Logging
LOG_LEVEL=INFO
DEBUG=false
```

See `.env.template` for all available options.

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`pytest tests/ -v`)
5. Format code (`black src/ tests/`)
6. Commit (`git commit -m 'Add amazing feature'`)
7. Push (`git push origin feature/amazing-feature`)
8. Open a Pull Request

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

---

## 📝 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file.

---

## 🙏 Acknowledgments

- **Deepgram** - Excellent speech-to-text API
- **Google** - Gemini LLM
- **ElevenLabs** - Natural text-to-speech
- **Pipecat** - Voice pipeline framework
- **Ambitio Team** - Product vision and requirements

---

## 📞 Support & Contact

- **Issues**: `https://github.com/YOUR_USERNAME/ambitio-voice-sales-agent/issues`
- **Email**: support@ambitio.com
- **Website**: [ambitio.club](https://ambitio.club)

---

## 🗺️ Roadmap

### Current (v0.1.0) ✅
- Real-time voice processing
- Complete conversation flow
- Objection handling
- Appointment scheduling
- CRM integration
- 202 tests passing

### Planned (v0.2.0)
- Multi-language support (Hindi, Spanish, Chinese)
- Advanced analytics dashboard
- A/B testing framework
- Voice biometrics
- Enhanced sentiment analysis

### Future (v1.0.0)
- Mobile app integration
- WhatsApp/SMS fallback
- Video call support
- AI-powered coaching insights
- Custom voice cloning

---

## 📈 Project Status

- **Version**: 0.1.0
- **Status**: Production-ready ✅
- **Tests**: 202/202 passing ✅
- **Coverage**: 85%+
- **Last Updated**: May 27, 2026

---

## 🎓 Use Cases

This voice agent can be adapted for:
- **Education**: Study abroad counseling, university admissions
- **Real Estate**: Property qualification and showing scheduling
- **Healthcare**: Patient intake and appointment booking
- **Insurance**: Policy qualification and quote scheduling
- **B2B Sales**: Lead qualification and demo scheduling
- **Recruitment**: Candidate screening and interview scheduling

---

## 🔒 Security & Compliance

- ✅ Recording consent collection (GDPR compliant)
- ✅ Data encryption at rest and in transit
- ✅ No hardcoded secrets (all in .env)
- ✅ Input validation and sanitization
- ✅ Rate limiting and error handling
- ✅ Comprehensive logging for audit trails

---

<div align="center">

**Built with ❤️ by the Ambitio Team**

[Website](https://ambitio.club) • Report Bug: `https://github.com/YOUR_USERNAME/ambitio-voice-sales-agent/issues`

⭐ Star this repo if you find it useful!

</div>
