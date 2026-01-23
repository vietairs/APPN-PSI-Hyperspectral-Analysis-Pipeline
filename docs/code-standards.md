# Code Standards: PSI PlantScreen XY Analysis CLI

**Last Updated:** 2026-01-23 | **Python Version:** 3.10+ | **Framework:** Typer + Spectral Python
**By:** Harvey Nguyen
**Year:** 2026
**Organization:** Australia Plant Phenomics Network - La Trobe University Node

---

## Project Philosophy

**YAGNI · KISS · DRY**
- Build only what's asked
- Keep it simple and readable
- Avoid repetition through composition

---

## File Organization

### Directory Structure
```
PSI_pipline/
├── src/hsi_cli/
│   ├── __init__.py              # Package init, public exports
│   ├── cli.py                   # Typer CLI entry point
│   ├── reader.py                # HSIReader - BIL/HDR parsing
│   ├── band_exporter.py         # BandExporter - band image export
│   ├── plotter.py               # plot_spectra - spectral plots
│   ├── calibration.py           # Calibrator - white reference
│   └── utils.py                 # Validation & custom exceptions
├── tests/
│   ├── conftest.py              # Pytest fixtures
│   ├── test_reader.py
│   ├── test_calibration.py
│   ├── test_plotter.py
│   └── test_band_exporter.py
├── data/                        # Sample hyperspectral images
├── examples/                    # Example outputs (plots, images)
├── pyproject.toml               # Project metadata & dependencies
├── requirements.txt             # Pip-compatible dependencies
├── requirements-dev.txt         # Development dependencies
├── setup_env.sh                 # Automated setup script
├── README.md                    # User documentation
├── docs/
│   ├── tech-stack.md
│   ├── code-standards.md        # This file
│   ├── codebase-summary.md
│   └── system-architecture.md
└── .repomixignore               # Files excluded from repomix output
```

### File Naming
- **Python modules:** `kebab-case.py` with descriptive names
- **Test files:** `test_{module_name}.py`
- **Classes:** PascalCase (e.g., HSIReader, BandExporter)
- **Functions:** snake_case (e.g., plot_spectra, validate_coordinates)
- **Constants:** UPPER_SNAKE_CASE (rare in this project)

---

## Code Style & Quality

### Type Hints
**Mandatory for all functions:**
```python
# Good
def get_spectrum(
    self,
    x: int,
    y: int,
    calibrate: bool = False,
    calibrator: Calibrator | None = None
) -> Spectrum:
    """Extract spectrum at pixel coordinate."""
    ...

# Avoid
def get_spectrum(self, x, y, calibrate=False, calibrator=None):
    """Extract spectrum at pixel coordinate."""
    ...
```

**Guidelines:**
- Use `|` for union types (Python 3.10+)
- Use `Optional[T]` only for backward compat
- Annotate return types, especially for public APIs
- Use descriptive parameter names in type hints

### Docstrings
**Google-style docstrings required for public APIs:**
```python
def export(
    self,
    output_path: str | Path,
    grid: bool = True,
    grid_spacing: int | None = None
) -> None:
    """
    Export band as PNG/SVG/PDF with optional grid overlay.

    Args:
        output_path: Output file path (extension determines format)
        grid: Whether to show coordinate grid overlay
        grid_spacing: Grid line spacing in pixels (None = auto-detect)

    Returns:
        None (saves file to output_path)

    Raises:
        ValueError: If band_data is not 2D
    """
    ...
```

**For private methods, brief docstring is acceptable:**
```python
def _normalize(self, data: np.ndarray) -> np.ndarray:
    """Normalize band data to 0-1 range for visualization."""
    ...
```

### Error Handling
**Use custom exceptions from utils.py:**
```python
# Good
if x < 0 or x >= self.cols:
    raise CoordinateError(f"X coordinate {x} out of bounds [0, {self.cols})")

# Avoid
if x < 0 or x >= self.cols:
    raise ValueError(f"Invalid x: {x}")
```

**In CLI, catch and format for users:**
```python
@app.command()
def band(...):
    try:
        # Implementation
        ...
    except HSIError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except CoordinateError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
```

### Code Length
- **Target:** Keep functions under 30-40 lines
- **Maximum:** 60 lines for complex operations
- **Modules:** Keep under 300 lines; split into multiple files if needed

**Current module sizes:**
- `cli.py`: 380 lines (acceptable for entry point)
- `band_exporter.py`: 243 lines (focused on export logic)
- `reader.py`: ~250 lines (focused on parsing)
- `plotter.py`: ~50 lines (simple plotting wrapper)

### Imports
**Organize in groups:**
```python
# Standard library
from pathlib import Path
import csv
import sys

# Third-party
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from rich import print as rprint
import typer

# Local
from .reader import HSIReader
from .utils import HSIError, CoordinateError
```

---

## Testing Standards

### Test Organization
```python
# tests/test_band_exporter.py

import pytest
import numpy as np
from pathlib import Path
from hsi_cli.band_exporter import BandExporter

class TestBandExporter:
    """Test suite for BandExporter class."""

    @pytest.fixture
    def sample_band(self):
        """Create sample 2D band data."""
        return np.random.randint(0, 4095, (400, 500), dtype=np.uint16)

    def test_init_valid_data(self, sample_band):
        """BandExporter initializes with valid 2D data."""
        exporter = BandExporter(sample_band, wavelength=550.0, band_index=100)
        assert exporter.band_data.shape == (400, 500)
        assert exporter.wavelength == 550.0

    def test_init_invalid_dimensions(self):
        """BandExporter raises on 3D data."""
        bad_data = np.random.rand(400, 500, 3)
        with pytest.raises(ValueError, match="2D"):
            BandExporter(bad_data, 550.0, 100)
```

### Coverage Requirements
- **Minimum:** 80% code coverage
- **Target:** 90%+ for core modules (reader, band_exporter)
- **Acceptance:** All public methods tested

**Run coverage:**
```bash
pytest --cov=src/hsi_cli --cov-report=term-missing tests/
```

### Test Naming
- `test_{function_or_feature_name}` (e.g., `test_auto_grid_spacing`)
- `test_{feature}_with_{condition}` (e.g., `test_export_with_no_grid`)
- `test_{feature}_raises_{exception}` (e.g., `test_init_raises_on_invalid_dimensions`)

---

## Dependency Management

### pyproject.toml
```toml
[project]
name = "hsi-cli"
version = "1.0.0"
requires-python = ">=3.10"
dependencies = [
    "spectral>=0.24",      # Native BIL parsing
    "typer>=0.9",          # CLI framework
    "matplotlib>=3.8",     # Plotting backend
    "numpy>=1.26",         # Array operations
    "rich>=13.0",          # Terminal formatting
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "mypy",                # Type checking
    "ruff",                # Linting
]
```

### Version Pinning
- **Core dependencies:** Minimum version only (e.g., `typer>=0.9`)
- **Lock file:** `uv.lock` for reproducible installs
- **Dev dependencies:** Loose (auto-update safe)

---

## Validation & Checking

### Lint & Type Check
```bash
# Type checking (must pass)
mypy src/hsi_cli/

# Linting (warnings acceptable, no errors)
ruff check src/hsi_cli/

# Format check (informational)
ruff format --check src/hsi_cli/
```

### Pre-Commit Guidelines
- No confidential data (.env, credentials)
- No large binary files (>1MB)
- All syntax valid (Python -m py_compile)
- Type hints added to new functions
- Tests passing locally

---

## API Design Principles

### Public vs Private
- **Public (exported in __init__.py):** HSIReader, BandExporter, plot_spectra
- **Semi-public (module imports):** Calibrator, Spectrum
- **Private (internal only):** _normalize, _auto_grid_spacing, utilities

### Parameter Conventions
**Reading from file:**
```python
def get_spectrum(self, x: int, y: int, ...) -> Spectrum:
    """Extract spectrum at pixel (x, y)."""
```

**CLI options (use full names):**
```bash
hsi band --wavelength 550 --output result.png --grid-spacing 50
```

**Python API (use camelCase or snake_case consistently):**
```python
# Consistent: use snake_case
exporter.export(
    output_path="band.png",
    grid=True,
    grid_spacing=50,
    grid_color="auto"
)
```

---

## Documentation Standards

### README.md
- Feature summary
- Installation instructions (UV + pip fallback)
- Usage examples (CLI + Python API)
- Troubleshooting guide
- Project structure diagram

### Module Docstrings
Include at top of each module:
```python
"""Band image export with optional coordinate grid overlay.

This module provides professional visualization of single hyperspectral
bands with auto-detected grid spacing and color.
"""
```

### Example Code
Keep examples in README and as comments:
```python
# Example: Export band with custom grid
exporter = BandExporter(band_data, wavelength=550.0, band_index=100)
exporter.export(
    'output.png',
    grid_spacing=50,
    grid_color='cyan',
    normalize='percentile'
)
```

---

## Common Patterns

### Loading HSI Files
```python
from hsi_cli import HSIReader

reader = HSIReader('data/sample.hdr')
rows, cols, bands = reader.shape
wavelengths = reader.wavelengths  # List of 480 values
```

### Extracting Data
```python
# Single spectrum
spectrum = reader.get_spectrum(x=250, y=200)
intensity_values = spectrum.values  # 1D array of 480 bands

# Single band
band_data, wavelength, is_calibrated = reader.get_band(band_index=100)
# band_data is 2D: (rows, cols)

# Multiple spectra
coords = [(100, 100), (200, 200), (300, 300)]
spectra = reader.get_spectra_batch(coords)
```

### Exporting
```python
# Band as image
from hsi_cli.band_exporter import BandExporter
exporter = BandExporter(band_data, wavelength=550.0, band_index=100)
exporter.export('output.png', grid=True, grid_spacing=50)

# Spectra as plot
from hsi_cli import plot_spectra
plot_spectra([spectrum1, spectrum2], 'plot.png')
```

---

## Changelog Entry Format

When documenting changes, use this format:

**For Features:**
```
feat: add band export with grid overlay
- New BandExporter class in band_exporter.py
- Auto-detect grid spacing and color
- Support normalize (percentile/minmax/none)
```

**For Fixes:**
```
fix: correct wavelength index lookup in get_band()
- Edge case when wavelength not in bands list
```

**For Docs:**
```
docs: update README with band command examples
- Add section "Export Single Band Image"
- Include grid customization options
```

---

## Security Best Practices

1. **File Paths:** Always validate via Typer `exists=True`
2. **User Input:** Validate coordinates before array access
3. **Exceptions:** Catch specific exceptions, don't suppress silently
4. **Logging:** Use rich for formatted output (no print statements)
5. **Dependencies:** Review new packages for known vulnerabilities

---

## Performance Optimization

### Memory-Mapped Access
```python
# Spectral Python handles this automatically
# No need to load entire BIL into RAM
reader = HSIReader('large_file.hdr')  # Fast, safe
spectrum = reader.get_spectrum(x, y)  # Memory-efficient
```

### Avoid Common Pitfalls
```python
# BAD: Loads entire image into memory
band_data = reader._img[:, :, band_index].copy()

# GOOD: Direct access, no copy
band_data = reader._img[:, :, band_index]

# BAD: Loops over pixels
for y in range(rows):
    for x in range(cols):
        pixel = reader.get_spectrum(x, y)  # Slow!

# GOOD: Vectorized
spectra = reader.get_spectra_batch([(x, y) for x in range(cols) for y in range(rows)])
```

---

## Maintenance Guidelines

### Updating Dependencies
```bash
# Check for outdated packages
pip list --outdated

# Update with constraints
uv pip install --upgrade spectral typer matplotlib
```

### Adding New Features
1. Write test first (TDD approach)
2. Implement feature
3. Update docstrings and type hints
4. Update README.md with examples
5. Update this standards file if new patterns emerge
6. Run full test suite before committing

### Debugging
```bash
# Enable verbose output in CLI
hsi band --file data.hdr --index 100 -v  # Future enhancement

# Python debugging
import pdb; pdb.set_trace()  # In Python code

# Check memory usage
import tracemalloc
tracemalloc.start()
# ... code ...
print(tracemalloc.get_traced_memory())
```
