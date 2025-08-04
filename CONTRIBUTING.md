# Contributing to Tap2Tip

Thank you for your interest in contributing to Tap2Tip! This document provides guidelines and information for contributors.

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- PostgreSQL database
- Git
- Code editor (VS Code recommended)

### Development Setup

1. **Fork and clone the repository**
   ```bash
   git clone https://github.com/your-username/Tap2Tip.git
   cd Tap2Tip
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install development dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up pre-commit hooks**
   ```bash
   pip install pre-commit
   pre-commit install
   ```

5. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your test configuration
   ```

6. **Initialize test database**
   ```bash
   alembic upgrade head
   ```

## 🧑‍💻 Development Guidelines

### Code Style

We use several tools to maintain code quality:

- **Black**: Code formatting
- **Flake8**: Linting and style checking
- **MyPy**: Static type checking
- **isort**: Import sorting

Run all checks before committing:

```bash
# Format code
black src/ tests/

# Sort imports
isort src/ tests/

# Lint code
flake8 src/ tests/

# Type check
mypy src/

# Run tests
pytest --cov=src --cov-report=term-missing
```

### Code Structure

- Use type hints for all function parameters and return values
- Write docstrings for all classes and functions
- Keep functions small and focused
- Use descriptive variable and function names
- Follow PEP 8 style guidelines

### Example Code Style

```python
"""
Module docstring describing the purpose.
"""

import logging
from typing import Dict, List, Optional
from decimal import Decimal

logger = logging.getLogger(__name__)


class ExampleClass:
    """
    Class docstring describing the purpose and usage.
    
    Attributes:
        attribute_name: Description of the attribute
    """
    
    def __init__(self, param: str) -> None:
        """
        Initialize the class.
        
        Args:
            param: Description of parameter
        """
        self.attribute_name = param
    
    async def example_method(
        self, 
        required_param: str, 
        optional_param: Optional[int] = None
    ) -> Dict[str, str]:
        """
        Method docstring describing what it does.
        
        Args:
            required_param: Description of required parameter
            optional_param: Description of optional parameter
            
        Returns:
            Dictionary containing the result
            
        Raises:
            ValueError: When invalid input is provided
        """
        if not required_param:
            raise ValueError("required_param cannot be empty")
        
        logger.info(f"Processing {required_param}")
        
        return {"result": required_param}
```

## 🧪 Testing

### Writing Tests

- Write tests for all new functionality
- Aim for 100% test coverage
- Use descriptive test names that explain what is being tested
- Test both success and failure cases
- Use pytest fixtures for common test data

### Test Structure

```python
import pytest
from unittest.mock import AsyncMock, MagicMock

from src.example_module import ExampleClass


class TestExampleClass:
    """Test cases for ExampleClass."""
    
    @pytest.fixture
    def example_instance(self):
        """Create an ExampleClass instance for testing."""
        return ExampleClass("test_param")
    
    @pytest.mark.asyncio
    async def test_example_method_success(self, example_instance):
        """Test successful execution of example_method."""
        result = await example_instance.example_method("test_input")
        
        assert result["result"] == "test_input"
    
    @pytest.mark.asyncio
    async def test_example_method_invalid_input(self, example_instance):
        """Test example_method with invalid input."""
        with pytest.raises(ValueError, match="cannot be empty"):
            await example_instance.example_method("")
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_bot.py

# Run specific test
pytest tests/test_bot.py::TestTelegramBot::test_tip_command_success

# Run tests with verbose output
pytest -v
```

## 📝 Commit Guidelines

### Commit Message Format

Use the following format for commit messages:

```
type(scope): brief description

Detailed explanation of what changed and why.

Fixes #issue_number
```

### Commit Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

### Examples

```
feat(bot): add /balance command for tip balance info

Add new command that displays information about the tip processing
system and queue status to help users understand how tips work.

Fixes #123
```

```
fix(hathor): handle network timeout in transaction submission

Add retry logic and proper error handling for network timeouts
when submitting transactions to the Hathor network.

Fixes #456
```

## 🔄 Pull Request Process

### Before Submitting

1. Ensure all tests pass: `pytest`
2. Run code quality checks: `black`, `flake8`, `mypy`
3. Update documentation if needed
4. Add tests for new functionality
5. Update CHANGELOG.md if applicable

### Pull Request Template

When creating a pull request, include:

```markdown
## Description
Brief description of the changes made.

## Type of Change
- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Testing
- [ ] Added tests for new functionality
- [ ] All tests pass locally
- [ ] Code coverage maintained/improved

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No new warnings introduced

## Related Issues
Fixes #issue_number
```

### Review Process

1. Submit pull request with clear description
2. Wait for automated checks to pass
3. Address any review feedback
4. Ensure all tests pass
5. Maintainer will merge when approved

## 🐛 Reporting Issues

### Bug Reports

Use the bug report template and include:

- Clear description of the issue
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Relevant logs or error messages

### Feature Requests

Use the feature request template and include:

- Clear description of the proposed feature
- Use case and motivation
- Possible implementation approach
- Any related issues or discussions

## 📚 Documentation

### Types of Documentation

- **Code Documentation**: Docstrings and inline comments
- **API Documentation**: Function and class documentation
- **User Documentation**: README and usage guides
- **Developer Documentation**: This contributing guide

### Documentation Guidelines

- Keep documentation up to date with code changes
- Use clear, concise language
- Include examples where helpful
- Document all public APIs
- Update README for user-facing changes

## 🏷️ Release Process

### Versioning

We use [Semantic Versioning](https://semver.org/):

- **MAJOR**: Breaking changes
- **MINOR**: New features (backwards compatible)
- **PATCH**: Bug fixes (backwards compatible)

### Release Steps

1. Update version in relevant files
2. Update CHANGELOG.md
3. Create release branch
4. Run full test suite
5. Create and tag release
6. Deploy to production (if applicable)

## 🤝 Community Guidelines

### Code of Conduct

- Be respectful and inclusive
- Welcome newcomers and help them learn
- Focus on constructive feedback
- Respect different viewpoints and experiences

### Communication

- Use clear, professional language
- Be patient with questions and feedback
- Provide context for your suggestions
- Thank contributors for their time and effort

## 📞 Getting Help

If you need help with contributing:

- Check existing documentation
- Search existing issues and discussions
- Ask questions in GitHub Discussions
- Join our Telegram support group
- Contact maintainers directly if needed

## 🎉 Recognition

Contributors are recognized in:

- GitHub contributors list
- CHANGELOG.md for significant contributions
- README.md acknowledgments
- Release notes for major features

Thank you for contributing to Tap2Tip! 🚀
