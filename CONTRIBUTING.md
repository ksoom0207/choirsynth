# Contributing to ChoirSynth

Thank you for your interest in contributing to ChoirSynth! This document provides guidelines and information for contributors.

## Getting Started

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/yourusername/choirsynth.git
   cd choirsynth
   ```
3. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
4. Install development dependencies:
   ```bash
   pip install -r requirements-dev.txt
   ```

## Development Workflow

1. Create a new branch for your feature:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes and add tests

3. Run the test suite:
   ```bash
   pytest tests/ -v
   ```

4. Check code style:
   ```bash
   black choirsynth tests
   flake8 choirsynth tests
   mypy choirsynth
   ```

5. Commit your changes:
   ```bash
   git commit -m "Add: your feature description"
   ```

6. Push and create a pull request

## Code Style

- Follow PEP 8 guidelines
- Use Black for code formatting
- Add type hints to all functions
- Write docstrings for all public functions and classes

## Testing

- Write tests for all new features
- Maintain at least 80% code coverage
- Use pytest fixtures for common test data

## Commit Messages

Use conventional commit format:
- `Add:` for new features
- `Fix:` for bug fixes
- `Update:` for enhancements
- `Refactor:` for code improvements
- `Docs:` for documentation
- `Test:` for test-related changes

## Pull Request Guidelines

1. Update documentation if needed
2. Add tests for new features
3. Ensure all tests pass
4. Update CHANGELOG.md if applicable
5. Request review from maintainers

## Questions?

Open an issue or reach out to the maintainers.

Thank you for contributing!
