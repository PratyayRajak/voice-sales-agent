# Contributing to Ambitio Voice Sales Agent

Thank you for your interest in contributing to the Ambitio Voice Sales Agent! This document provides guidelines and instructions for contributing.

---

## 🤝 How to Contribute

### Reporting Bugs

If you find a bug, please create an issue with:
- Clear description of the bug
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Relevant logs or error messages

### Suggesting Features

Feature requests are welcome! Please create an issue with:
- Clear description of the feature
- Use case and benefits
- Proposed implementation (if applicable)
- Any relevant examples or mockups

### Submitting Pull Requests

1. **Fork the repository**
2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes**
4. **Write/update tests**
5. **Run tests and linting**
   ```bash
   pytest tests/ -v
   black src/ tests/
   ruff check src/ tests/
   mypy src/
   ```
6. **Commit your changes**
   ```bash
   git commit -m "feat: add amazing feature"
   ```
7. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```
8. **Open a Pull Request**

---

## 📝 Commit Message Guidelines

We follow [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `style:` - Code style changes (formatting, etc.)
- `refactor:` - Code refactoring
- `test:` - Adding or updating tests
- `chore:` - Maintenance tasks

**Examples:**
```
feat: add multi-language support for Spanish
fix: resolve interruption detection timeout issue
docs: update API key setup instructions
test: add property-based tests for data validation
```

---

## 🧪 Testing Guidelines

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_conversation_manager.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run only unit tests
pytest tests/ -m unit

# Run only integration tests
pytest tests/ -m integration
```

### Writing Tests

- Write tests for all new features
- Maintain or improve code coverage
- Use descriptive test names
- Follow existing test patterns
- Use fixtures for common setup

**Example:**
```python
def test_data_validator_validates_email_format():
    """Test that DataValidator correctly validates email format."""
    validator = DataValidator()
    result = validator.validate_email("user@example.com")
    assert result.is_valid is True
    assert result.normalized_value == "user@example.com"
```

---

## 🎨 Code Style Guidelines

### Python Style

We use:
- **black** for code formatting
- **ruff** for linting
- **mypy** for type checking

```bash
# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type check
mypy src/
```

### Code Standards

- Follow PEP 8
- Use type hints
- Write docstrings for all public functions/classes
- Keep functions focused and small
- Use meaningful variable names
- Add comments for complex logic

**Example:**
```python
def validate_email(self, email: str) -> ValidationResult:
    """
    Validate and normalize an email address.
    
    Args:
        email: Email address to validate
        
    Returns:
        ValidationResult with validation status and normalized email
        
    Validates: Requirements 4.6, 12.2
    """
    if not email:
        return ValidationResult(
            is_valid=False,
            error_message="Email address is required"
        )
    # ... rest of implementation
```

---

## 📚 Documentation Guidelines

### Code Documentation

- Add docstrings to all public functions, classes, and modules
- Use Google-style docstrings
- Include type hints
- Reference requirements when applicable

### README Updates

- Update README.md for new features
- Add examples for new functionality
- Update configuration sections if needed

### Changelog

- Update CHANGELOG.md for significant changes
- Follow [Keep a Changelog](https://keepachangelog.com/) format

---

## 🔍 Code Review Process

### What We Look For

- **Functionality**: Does it work as intended?
- **Tests**: Are there adequate tests?
- **Code Quality**: Is it clean and maintainable?
- **Documentation**: Is it well-documented?
- **Performance**: Are there any performance concerns?
- **Security**: Are there any security issues?

### Review Timeline

- Initial review within 2-3 business days
- Follow-up reviews within 1-2 business days
- Merge after approval from at least one maintainer

---

## 🚀 Development Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Redis 6+
- Git

### Setup Steps

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/ambitio-voice-sales-agent.git
cd ambitio-voice-sales-agent

# Add upstream remote
git remote add upstream https://github.com/ambitio/ambitio-voice-sales-agent.git

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies (including dev dependencies)
pip install -e ".[dev]"

# Setup pre-commit hooks
pre-commit install

# Copy environment template
cp .env.template .env
# Edit .env with your API keys

# Initialize database
python -m src.database.migrations

# Run tests
pytest tests/ -v
```

---

## 🐛 Debugging Tips

### Enable Debug Logging

```bash
# In .env
LOG_LEVEL=DEBUG
DEBUG=true
```

### Check Logs

```bash
# View real-time logs
tail -f logs/voice_agent.log

# View error logs
tail -f logs/errors.log
```

### Run Tests in Debug Mode

```bash
# Run with verbose output
pytest tests/ -vv -s

# Run specific test with debugging
pytest tests/test_conversation_manager.py::test_greeting_phase -vv -s
```

---

## 📋 Checklist Before Submitting PR

- [ ] Code follows style guidelines (black, ruff, mypy pass)
- [ ] All tests pass locally
- [ ] New tests added for new features
- [ ] Documentation updated (docstrings, README, etc.)
- [ ] Commit messages follow conventional commits
- [ ] No sensitive data (API keys, passwords) in code
- [ ] Branch is up to date with main
- [ ] PR description clearly explains changes

---

## 🎯 Areas for Contribution

### High Priority

- Multi-language support (Hindi, Spanish, Chinese)
- Advanced analytics dashboard
- Performance optimizations
- Additional CRM integrations

### Medium Priority

- A/B testing framework
- Voice biometrics
- Enhanced sentiment analysis
- Mobile app integration

### Good First Issues

- Documentation improvements
- Test coverage improvements
- Bug fixes
- Code refactoring

---

## 💬 Communication

### Channels

- **GitHub Issues**: Bug reports and feature requests
- **GitHub Discussions**: General questions and discussions
- **Email**: support@ambitio.com for sensitive issues

### Response Times

- Issues: 2-3 business days
- Pull Requests: 2-3 business days for initial review
- Discussions: Best effort

---

## 📜 Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors.

### Our Standards

- Be respectful and inclusive
- Accept constructive criticism gracefully
- Focus on what's best for the community
- Show empathy towards others

### Unacceptable Behavior

- Harassment or discrimination
- Trolling or insulting comments
- Personal or political attacks
- Publishing others' private information

### Enforcement

Violations may result in temporary or permanent ban from the project.

---

## 🙏 Thank You!

Your contributions make this project better for everyone. We appreciate your time and effort!

---

**Questions?** Feel free to open an issue or reach out to support@ambitio.com
