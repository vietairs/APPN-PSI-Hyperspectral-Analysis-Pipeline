# Hyperspectral Image Analysis CLI

Python CLI tool for analyzing hyperspectral BIL/HDR images from PSI PlantScreen XY plant phenotyping system.

## Features

- **BIL/HDR Reader**: Parse PSI custom hyperspectral format (12-bit, 480 bands)
- **Spectral Extraction**: Extract spectral signatures at pixel coordinates
- **Batch Processing**: Process multiple pixels from CSV file
- **Optional Calibration**: Apply white reference calibration
- **Plotting**: Generate publication-quality spectral plots (PNG, SVG, PDF)
- **CLI Interface**: User-friendly Typer-based command-line interface

## Installation

### Prerequisites

- Python 3.10+
- UV package manager (recommended, [installation guide](https://github.com/astral-sh/uv))
  - Or use standard pip (slower but works everywhere)

### Quick Setup (Automated Script)

```bash
# Clone/navigate to project directory
cd PSI_pipline

# Run setup script (auto-detects UV or falls back to pip)
./setup_env.sh

# Activate virtual environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows
```

### Manual Setup

**Option 1: Using UV (Recommended - 10-100x faster)**

```bash
# Create virtual environment
uv venv

# Activate virtual environment
source .venv/bin/activate  # macOS/Linux

# Install dependencies
uv pip install -e ".[dev]"
```

**Option 2: Using Standard Pip**

```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # macOS/Linux

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements-dev.txt

# Install project in editable mode
pip install -e .
```

## Usage

### File Information

Display metadata about hyperspectral image:

```bash
hsi info --file data/sample.hdr
```

Output:
```
┏━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Property             ┃ Value                       ┃
┡━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Shape (H×W×B)        │ 400 × 500 × 480             │
│ Wavelength Range     │ 349.50 - 899.88 nm          │
│ Calibration File     │ Not found                   │
│ Bit Depth            │ 12                          │
└──────────────────────┴─────────────────────────────┘
```

### Extract Spectral Signature (Single Pixel)

```bash
hsi spectrum --file data/sample.hdr --x 250 --y 200 --output spectrum.png
```

### Batch Processing (Multiple Pixels)

Create a CSV file with coordinates:

```csv
x,y
100,100
200,200
300,300
```

Then run:

```bash
hsi spectrum --file data/sample.hdr --coords coords.csv --output multi_spectrum.png
```

### With Calibration

Apply white reference calibration (requires `_calibFrame.hdr` file):

```bash
hsi spectrum --file data/sample.hdr --x 250 --y 200 --calibrate --output calibrated.png
```

### Advanced Options

```bash
# Output as SVG (vector format)
hsi spectrum --file data/sample.hdr --x 250 --y 200 --output plot.svg

# Custom DPI for PNG
hsi spectrum --file data/sample.hdr --x 250 --y 200 --output high_res.png --dpi 600
```

## Python API

Use as a library in your Python code:

```python
from hsi_cli import HSIReader, plot_spectrum

# Open hyperspectral image
reader = HSIReader('data/sample.hdr')

# Get image info
print(f"Shape: {reader.shape}")  # (rows, cols, bands)
print(f"Wavelengths: {reader.wavelengths[:5]}")  # First 5 bands

# Extract spectrum at pixel
spectrum = reader.get_spectrum(x=250, y=200)
print(f"Mean intensity: {spectrum.values.mean()}")

# Plot
plot_spectrum(spectrum, 'output.png')

# Batch extraction
coords = [(100, 100), (200, 200), (300, 300)]
spectra = reader.get_spectra_batch(coords)
```

## Project Structure

```
PSI_pipline/
├── src/hsi_cli/
│   ├── __init__.py       # Package exports
│   ├── cli.py            # CLI commands (Typer)
│   ├── reader.py         # BIL/HDR parser
│   ├── calibration.py    # Calibration support
│   ├── plotter.py        # Matplotlib plotting
│   └── utils.py          # Validation utilities
├── tests/
│   ├── test_reader.py
│   ├── test_calibration.py
│   └── test_plotter.py
├── data/                 # Sample hyperspectral images
├── pyproject.toml        # Project configuration
└── README.md
```

## File Format

PSI PlantScreen XY uses a custom BIL (Band Interleaved by Line) format:

- **HDR file**: Plain text header with metadata
- **BIL file**: Binary data (12-bit values in uint16)
- **Calibration frame**: Optional `*_calibFrame.hdr/.bil` files

Example HDR structure:
```
BYTEORDER I
LAYOUT BIL
NROWS 400
NCOLS 500
NBANDS 480
NBITS 12
WAVELENGTHS
349.50
350.66
...
WAVELENGTHS_END
```

## Development

### Run Tests

```bash
# Activate venv first
source .venv/bin/activate

# Run tests with coverage
pytest -v --cov=src/hsi_cli --cov-report=term-missing
```

### Code Quality

```bash
# Type checking
mypy src/

# Linting
ruff check src/
```

## Troubleshooting

### "Calibration file not found"

If you see this warning, it means no `_calibFrame.hdr` file exists alongside your data file. Calibration is optional - the tool will work without it.

### "Coordinates out of bounds"

Check your x,y values:
- X must be 0 to (width - 1)
- Y must be 0 to (height - 1)
- Use `hsi info` to see image dimensions

### Memory Issues with Large Files

The tool uses memory-mapped files for efficiency. Even 200MB+ BIL files should work with minimal RAM usage.

## License

MIT License

## Authors

Developed for PSI PlantScreen XY hyperspectral imaging system.
