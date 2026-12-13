# OpenBSA Documentation

Comprehensive documentation for the Open Battery Simulation Agent project.

## 📚 Documentation Overview

This documentation provides complete coverage of OpenBSA, including:

- **User Guide**: Getting started, tutorials, and usage examples
- **API Reference**: Comprehensive API documentation from docstrings
- **Developer Guide**: Architecture, development workflow, and contribution guidelines
- **Tutorials**: Step-by-step guides for common tasks

## 🚀 Quick Generation

### Option 1: Automated Script (Recommended)

```bash
# Generate all documentation
python generate_docs.py --all

# Or individual components
python generate_docs.py --setup    # Setup environment
python generate_docs.py --build    # Build HTML docs
python generate_docs.py --serve    # Serve locally
python generate_docs.py --analyze  # Check coverage
```

### Option 2: Manual Sphinx Build

```bash
# Install requirements
pip install -r docs/requirements.txt

# Generate API docs
sphinx-apidoc -o docs/api modules --force --separate

# Build HTML documentation  
cd docs
make html

# Serve locally
cd _build/html
python -m http.server 8080
```

## 📊 Current Coverage

- **Files analyzed**: 67
- **Documentation coverage**: 83.6%
- **Functions documented**: 565+
- **Classes documented**: 31+

## 📖 Documentation Structure

```
docs/
├── index.rst              # Main documentation index
├── getting_started.md     # Installation and setup
├── architecture.md        # System architecture
├── development.md         # Developer guidelines
├── tutorials/             # Step-by-step tutorials
│   ├── index.md          # Tutorial overview
│   └── ...               # Individual tutorials
├── api/                  # Auto-generated API docs
├── _build/html/          # Generated HTML documentation
└── _static/              # Static assets
```

## 🌐 Available Formats

- **HTML**: Interactive web documentation with search
- **PDF**: Printable documentation (requires LaTeX)
- **Mobile**: Responsive design for mobile devices

## 🔧 Documentation Types

### 1. **Sphinx + AutoAPI** (Current)
- ✅ Automatic docstring extraction
- ✅ Professional HTML theme
- ✅ Cross-referencing and search
- ✅ Multiple output formats
- ✅ GitHub Pages integration

### 2. **Alternative Options**
- **MkDocs**: Markdown-based documentation
- **GitBook**: Online documentation platform
- **Jupyter Books**: Interactive notebook-based docs
- **pdoc**: Lightweight API documentation

## 🚀 Deployment Options

### GitHub Pages (Automated)
Documentation is automatically built and deployed on push to main branch.

### Local Development
```bash
python generate_docs.py --serve
# Open http://localhost:8080
```

### Docker Deployment
```bash
# Build documentation container
docker build -f docs/Dockerfile -t openbsa-docs .

# Run documentation server
docker run -p 8080:80 openbsa-docs
```

## 📝 Writing Documentation

### Docstring Style (Google Format)
```python
def example_function(param1: str, param2: int) -> bool:
    """Brief description of the function.
    
    Longer description explaining behavior and usage.
    
    Args:
        param1: Description of first parameter.
        param2: Description of second parameter.
        
    Returns:
        Description of return value.
        
    Raises:
        ValueError: When parameter is invalid.
        
    Example:
        >>> result = example_function("test", 42)
        >>> print(result)
        True
    """
    return True
```

### Markdown Files
- Use clear headings and structure
- Include code examples
- Add cross-references where helpful
- Keep paragraphs concise

### Tutorial Structure
1. **Overview**: What will be learned
2. **Prerequisites**: Required knowledge/setup
3. **Step-by-step**: Detailed instructions
4. **Results**: Expected outcomes
5. **Next Steps**: Related tutorials

## 🛠️ Maintenance

### Regular Updates
- Update documentation with new features
- Review and improve existing content
- Fix broken links and references
- Update examples and screenshots

### Quality Checks
```bash
# Check documentation coverage
python generate_docs.py --analyze

# Build and test locally
python generate_docs.py --build
python generate_docs.py --serve

# Lint documentation
sphinx-build -b linkcheck docs docs/_build/linkcheck
```

## 🤝 Contributing to Documentation

1. **Improve Docstrings**: Add/improve function and class documentation
2. **Write Tutorials**: Create guides for common use cases
3. **Fix Issues**: Correct errors or unclear explanations
4. **Add Examples**: Provide practical code examples
5. **Update Architecture**: Keep architectural documentation current

### Documentation Guidelines
- Write clear, concise explanations
- Include practical examples
- Use consistent formatting
- Cross-reference related content
- Test all code examples

## 📞 Getting Help

- **Issues**: Report documentation problems on GitHub
- **Discussions**: Ask questions in GitHub Discussions
- **Contributing**: See `development.md` for contribution guidelines
- **Contact**: Reach out to maintainers for major changes

---

**OpenBSA Documentation** - Comprehensive guides for battery simulation and analysis.