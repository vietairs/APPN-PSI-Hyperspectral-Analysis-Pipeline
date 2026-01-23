# Hyperspectral Image Analysis CLI

Python CLI tool for analyzing hyperspectral BIL/HDR images from PSI PlantScreen XY plant phenotyping system.

## Features

- **BIL/HDR Reader**: Parse PSI custom hyperspectral format (12-bit, 480 bands)
- **Spectral Extraction**: Extract spectral signatures at pixel coordinates
- **Band Export**: Export single bands as greyscale images with grid overlay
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

### Export Single Band Image

Export a hyperspectral band as a greyscale PNG with automatic grid overlay:

**By band index:**
```bash
hsi band --file data/sample.hdr --index 100 --output band_100.png
```

**By wavelength (finds closest match):**
```bash
hsi band --file data/sample.hdr --wavelength 550 --output band_550nm.png
```

**With custom grid settings:**
```bash
hsi band --file data/sample.hdr --index 100 \
  --grid-spacing 50 --grid-color cyan --grid-alpha 0.8 \
  --output band_custom_grid.png
```

**With calibration:**
```bash
hsi band --file data/sample.hdr --index 100 --calibrate --output band_calibrated.png
```

**Grid Customization Options:**
- `--grid/--no-grid`: Toggle coordinate grid overlay (default: on)
- `--grid-spacing INT`: Grid line spacing in pixels (auto-detected if not specified)
- `--grid-color {auto|cyan|yellow|white|black}`: Grid color (default: auto-detects based on image brightness)
- `--grid-alpha 0.0-1.0`: Grid transparency (default: 0.7)
- `--normalize {percentile|minmax|none}`: Intensity normalization method (default: percentile)
- `--colorbar/--no-colorbar`: Toggle intensity colorbar (default: on)
- `--dpi INT`: Output resolution in DPI (default: 150)

**Workflow: Visual Pixel Selection**

The grid overlay helps you identify pixel coordinates for spectral analysis:

```bash
# Step 1: Export band image with grid to visualize spatial patterns
hsi band --file data/plant_scan.hdr --wavelength 680 --output red_edge.png

# Step 2: Open image and visually identify interesting regions
# Example: See healthy leaf at (x=320, y=180) and stressed leaf at (x=450, y=220)

# Step 3: Extract spectra at identified coordinates
cat > selected_pixels.csv << EOF
x,y
320,180
450,220
100,100
EOF

# Step 4: Plot spectral signatures for comparison
hsi spectrum --file data/plant_scan.hdr --coords selected_pixels.csv --output comparison.png
```

This workflow enables visual exploration followed by targeted spectral analysis.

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

### Calibration File Detection

The CLI automatically detects calibration files using a fallback strategy:

**Tier 1: Exact Match (Preferred)**
```bash
# Data file:   20240215_sample.hdr
# Calibration: 20240215_sample_calibFrame.hdr  ✓ Exact match
```

**Tier 2: Date Prefix Match (Fallback)**
```bash
# Data file:   20240215_sample.hdr
# Calibration: 2024-02-15--07-01-20_round-0_cam-2_calibFrame.hdr  ✓ Date match
```

When multiple calibration files match the same date, the alphabetically first file is used. A warning message shows which file was selected.

**Manual Override**

Specify exact calibration file when auto-detection is insufficient:

```bash
hsi spectrum --file data.hdr \
  --calib-file path/to/specific_calibFrame.hdr \
  --x 250 --y 200 \
  --output calibrated.png
```

Use manual override when:
- Multiple calibration files exist for the same date
- Calibration file has non-standard naming
- Calibration file is in a different directory
- Testing with specific calibration data

### Advanced Options

```bash
# Output as SVG (vector format)
hsi spectrum --file data/sample.hdr --x 250 --y 200 --output plot.svg

# Custom DPI for PNG
hsi spectrum --file data/sample.hdr --x 250 --y 200 --output high_res.png --dpi 600

# Specify exact calibration file (bypass auto-detection)
hsi spectrum --file data/sample.hdr \
  --calib-file data/custom_calibration.hdr \
  --x 250 --y 200 \
  --output calibrated.png
```

## Python API

Use as a library in your Python code:

```python
from hsi_cli import HSIReader, plot_spectrum
from hsi_cli.band_exporter import BandExporter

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

# Export single band as image
band_data, wavelength, calibrated = reader.get_band(band_index=100)
exporter = BandExporter(band_data, wavelength, band_index=100)
exporter.export('band_100.png', grid=True, grid_spacing=50, grid_color='auto')
```

## Project Structure

```
PSI_pipline/
├── src/hsi_cli/
│   ├── __init__.py          # Package exports
│   ├── cli.py               # CLI commands (Typer)
│   ├── reader.py            # BIL/HDR parser
│   ├── calibration.py       # Calibration support
│   ├── plotter.py           # Matplotlib plotting
│   ├── band_exporter.py     # Band image export with grid overlay
│   └── utils.py             # Validation utilities
├── tests/
│   ├── test_reader.py
│   ├── test_calibration.py
│   ├── test_plotter.py
│   └── test_band_exporter.py
├── data/                    # Sample hyperspectral images
├── pyproject.toml           # Project configuration
└── README.md
```

## File Format

PSI PlantScreen XY uses a custom BIL (Band Interleaved by Line) format:

- **HDR file**: Plain text header with metadata
- **BIL file**: Binary data (12-bit values in uint16)
- **Calibration frame**: Optional `*_calibFrame.hdr/.bil` files
  - Naming patterns:
    - Exact: `{data_stem}_calibFrame.hdr` (e.g., `20240215_sample_calibFrame.hdr`)
    - Date prefix: `{YYYY-MM-DD}*_calibFrame.hdr` (e.g., `2024-02-15--07-01-20_calibFrame.hdr`)
  - Auto-detected or manually specified via `--calib-file`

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

**Cause:** No matching calibration file found using auto-detection.

**Solution:**
1. Check calibration file naming:
   - Exact match: `{data_stem}_calibFrame.hdr`
   - Date prefix: `{YYYY-MM-DD}*_calibFrame.hdr` (where date matches `YYYYMMDD` in data file)

2. Verify calibration file is in same directory as data file

3. Use manual override if calibration file has non-standard name:
   ```bash
   hsi spectrum --file data.hdr --calib-file custom_calib.hdr --x 100 --y 100 --calibrate
   ```

**Example:**
```bash
# Check what calibration files exist
ls -la data/*_calibFrame.hdr

# Data file: 20240215_sample.hdr
# Expected exact: 20240215_sample_calibFrame.hdr
# Expected prefix: 2024-02-15*_calibFrame.hdr

# If neither exists, use manual override
hsi spectrum --file data/20240215_sample.hdr \
  --calib-file data/2024-02-14--10-00-00_calibFrame.hdr \
  --x 100 --y 100 --calibrate
```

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
