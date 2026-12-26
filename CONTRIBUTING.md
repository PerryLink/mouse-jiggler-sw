# Contributing to mouse-jiggler-sw

Thank you for your interest in this project!

## Project Status

This is a **personal/solo project** maintained by [PerryLink](https://github.com/PerryLink). It is primarily developed for personal use and shared publicly for anyone who finds it useful. There are no plans for a large contributor community at this time.

That said, bug reports, suggestions, and well-crafted pull requests are genuinely welcome.

---

## Reporting Issues

If you encounter a bug or unexpected behavior:

1. **Search existing issues** first to avoid duplicates.
2. **Open a new issue** with the following information:
   - Your operating system and Python version
   - The exact command you ran
   - The full error message or unexpected output
   - Steps to reproduce the problem

For questions or discussions, you can also reach out by email: [novelnexusai@outlook.com](mailto:novelnexusai@outlook.com)

---

## Development Environment Setup

**Prerequisites:** Python 3.10+, [Poetry](https://python-poetry.org/)

```bash
# 1. Fork and clone the repository
git clone https://github.com/PerryLink/mouse-jiggler-sw.git
cd mouse-jiggler-sw

# 2. Install dependencies (including dev dependencies)
poetry install

# 3. Activate the virtual environment
poetry shell

# 4. Run the test suite to verify everything works
pytest
```

The test suite should report **39 tests passing** on a clean setup.

---

## Code Style

This project follows [PEP 8](https://pep8.org/) conventions:

- **Indentation:** 4 spaces (no tabs)
- **Line length:** 88 characters max (Black-compatible)
- **Naming:** `snake_case` for variables and functions, `PascalCase` for classes
- **Imports:** standard library → third-party → local, each group separated by a blank line
- **Docstrings:** Only where logic is non-obvious; avoid redundant comments

Before submitting, please run a quick style check:

```bash
# Optional but appreciated
pip install flake8
flake8 src/mouse_jiggler --max-line-length 88
```

---

## Submitting a Pull Request

1. **Fork** the repository and create a branch from `main`:
   ```bash
   git checkout -b fix/describe-your-fix
   ```

2. **Write tests** for any new behavior or bug fix. The project uses `pytest` with `pytest-mock`.

3. **Ensure all tests pass:**
   ```bash
   pytest
   ```

4. **Commit** with a clear, concise message:
   ```
   fix: correct interval not being applied on reload
   feat: add --dry-run flag to start command
   ```

5. **Open a Pull Request** against the `main` branch. Describe:
   - What problem this solves
   - How you tested it

Pull requests that break existing tests or introduce untested code will not be merged.

---

## License

By contributing to this project, you agree that your contributions will be licensed under the [Apache License 2.0](LICENSE).
