# System Architecture: PSI PlantScreen XY Analysis CLI

**Last Updated:** 2026-01-23 | **Version:** 1.0.0
**By:** Harvey Nguyen
**Year:** 2026
**Organization:** Australia Plant Phenomics Network - La Trobe University Node

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI Layer                            │
│  (Typer Command Interface - cli.py)                         │
└────────┬──────────────────────┬──────────────────────┬──────┘
         │                      │                      │
    [info]                [spectrum]              [band]
         │                      │                      │
┌────────┴──────────────────────┴──────────────────────┴──────┐
│                     Core Processing Layer                   │
│                                                              │
│  ┌─────────────────┐  ┌──────────────┐  ┌───────────────┐ │
│  │  HSIReader      │  │ Calibrator   │  │ BandExporter  │ │
│  │  (reader.py)    │  │ (calib.py)   │  │ (band_exp.py) │ │
│  │                 │  │              │  │               │ │
│  │ • get_spectrum()│  │ • apply()    │  │ • export()    │ │
│  │ • get_band()    │  │ • auto-detect│  │ • _normalize()│ │
│  │ • get_spectra_  │  │              │  │ • _auto_grid()│ │
│  │   batch()       │  │              │  │               │ │
│  └─────────────────┘  └──────────────┘  └───────────────┘ │
│         ▲                     ▲                    ▲         │
│         │                     │                    │         │
│    ┌────┴──────┐  ┌──────────┴─────┐    ┌────────┴──────┐ │
│    │  Plotter  │  │  Utils (Errors)│    │  Matplotlib   │ │
│    │(plotter.py)  │  (utils.py)    │    │   (headless)  │ │
│    └───────────┘  └────────────────┘    └───────────────┘ │
└────────────┬─────────────────────────────────────────┬─────┘
             │                                         │
┌────────────┴──────────────────────┬──────────────────┴─────┐
│         Spectral Python (SPy)      │                       │
│  BilFile (Memory-Mapped Binary)    │  matplotlib backend   │
└────────────┬──────────────────────┬───────────────────────┘
             │                      │
┌────────────┴──────────────────────┴──────────────────────┐
│               File System Layer                           │
│                                                           │
│  HDR File         BIL File      Calibration Frame        │
│  (metadata)       (raw data)     (white reference)       │
└───────────────────────────────────────────────────────┘
```

---

## Data Models

### 1. Spectrum Object
**Purpose:** Represent 1D spectral data (single pixel across all bands)

```python
@dataclass
class Spectrum:
    """Single pixel spectrum (480 wavelengths)."""
    wavelengths: np.ndarray       # Shape: (480,) - nm values
    values: np.ndarray            # Shape: (480,) - intensity or reflectance
    metadata: dict                # Optional: x, y, timestamp, etc.
```

**Creation:**
```python
spectrum = reader.get_spectrum(x=250, y=200)
```

### 2. Band Data (2D Array)
**Purpose:** Represent spatial data for one wavelength

```python
band_data: np.ndarray             # Shape: (rows, cols) - 400×500 typical
wavelength: float                 # Single value in nm
band_index: int                   # 0-based index in spectral dimension
```

**Creation:**
```python
band_data, wavelength, is_calibrated = reader.get_band(
    band_index=100
)
```

### 3. HSI File Format
**HDR File (Plain Text):**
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
899.88
WAVELENGTHS_END
INTEGRATIONTIME 1000
GAIN 1.0
```

**BIL File (Binary):**
- **Layout:** Band Interleaved by Line
- **Data Type:** uint16 (16-bit unsigned)
- **Actual Bits:** 12-bit (max 4095)
- **Size:** 400 × 500 × 480 × 2 bytes = 183.7 MB

**Memory Access Pattern:**
```
img[y, x, band] → uint16 value in range [0, 4095]
```

---

## Processing Pipelines

### Pipeline 1: Spectral Extraction

```
1. User Request
   ├─ Single pixel: --x 250 --y 200
   └─ Batch: --coords coords.csv
        │
        ↓
2. Validation
   ├─ Check bounds: 0 ≤ x < cols, 0 ≤ y < rows
   └─ Raise CoordinateError if invalid
        │
        ↓
3. Data Extraction (HSIReader)
   ├─ Access via SPy BilFile: img[y, x, :]
   ├─ Get 1D array (480 values)
   └─ Create Spectrum object
        │
        ↓
4. Optional Calibration (Calibrator)
   ├─ Load calibration frame (same format)
   ├─ Extract same pixel from calib frame
   ├─ Reflectance = data / calib (per-band)
   └─ Update Spectrum.values
        │
        ↓
5. Plot Export (plotter.py)
   ├─ X-axis: wavelengths (nm)
   ├─ Y-axis: values (intensity or reflectance)
   ├─ Matplotlib PNG/SVG/PDF export
   └─ Output: publication-quality plot
```

**Key Advantages:**
- Memory-mapped file access (no full image load)
- Vectorized operations for batch processing
- Flexible calibration (auto-detect or manual)

### Pipeline 2: Band Export

```
1. User Request
   ├─ By index: --index 100
   └─ By wavelength: --wavelength 550
        │
        ↓
2. Band Selection (HSIReader)
   ├─ Find closest wavelength if needed
   ├─ Access via: img[:, :, band_index]
   ├─ Extract 2D array (400 × 500)
   └─ Return (band_data, wavelength, is_calibrated)
        │
        ↓
3. Optional Calibration (Calibrator)
   ├─ Extract same band from calib frame
   ├─ Reflectance = data / calib (element-wise)
   └─ Update band_data with reflectance values
        │
        ↓
4. Normalization (BandExporter._normalize)
   ├─ Method 1: Percentile clipping (robust)
   │  └─ Clip to 2%-98%, stretch to [0, 1]
   ├─ Method 2: Min-Max scaling
   │  └─ Stretch full range to [0, 1]
   └─ Method 3: None (keep raw values)
        │
        ↓
5. Grid Visualization (BandExporter)
   ├─ Auto-detect spacing: _auto_grid_spacing()
   │  └─ Target ~10 divisions on short axis
   │     → Returns 25/50/100/150 pixels
   ├─ Auto-detect color: _auto_grid_color()
   │  └─ Analyze mean brightness
   │     → Bright images: black grid
   │     → Dark images: cyan grid
   │     → Medium images: yellow grid
   └─ Grid settings: spacing, color, alpha
        │
        ↓
6. Image Export (BandExporter.export)
   ├─ Create matplotlib figure
   ├─ Display band as greyscale imshow
   ├─ Overlay grid if requested
   ├─ Add colorbar with label
   ├─ Add title: "Band {index} @ {wavelength} nm"
   ├─ Set high DPI for vector formats
   └─ Save PNG/SVG/PDF
```

**Key Features:**
- Auto-detected grid based on image characteristics
- Percentile normalization for robust contrast
- Grid color chosen by image brightness
- Colorbar distinguishes reflectance vs raw intensity

---

## Calibration Strategy

### Calibration File Detection (Tier System)

```
User specifies: --calibrate [--calib-file PATH]

1. Manual Override (if --calib-file specified)
   └─ Use exact path provided
   └─ No fallback

2. Auto-Detection (if --calib-file not specified)
   │
   ├─ Tier 1: Exact Match
   │  Data:  20240215_sample.hdr
   │  Match: 20240215_sample_calibFrame.hdr
   │  Status: ✓ If found, use this
   │
   ├─ Tier 2: Date Prefix Match
   │  Data:  20240215_sample.hdr
   │  Date extracted: 2024-02-15
   │  Search: 2024-02-15*_calibFrame.hdr
   │  Status: ✓ If found, use alphabetically first
   │
   └─ None Found
      Status: ✗ Warn user, skip calibration
```

### Calibration Application

```python
# Pseudocode
calibrated_spectrum = raw_spectrum / calibration_spectrum
# Per-band division: spectrum[i] / calib_spectrum[i]

# Safety:
# - If any calib band is 0, skip division for that band
# - Output stays in valid range due to uint16 limits
```

---

## Module Dependencies

### Dependency Graph

```
__init__.py
├─ HSIReader
│  ├─ spectral.io.envi (BilFile)
│  └─ utils (CoordinateError)
├─ BandExporter
│  ├─ numpy
│  ├─ matplotlib.pyplot
│  └─ utils (ValueError)
├─ plot_spectra
│  ├─ matplotlib
│  └─ (assumes Spectrum input)
└─ Calibrator
   ├─ HSIReader (uses for calib frame)
   ├─ pathlib
   └─ utils (HSIError)
```

### Import Pattern

**Public API (from __init__.py):**
```python
from hsi_cli import HSIReader, BandExporter, plot_spectra

# Or direct module import
from hsi_cli.band_exporter import BandExporter
from hsi_cli.calibration import Calibrator
```

**CLI Entry Point:**
```python
# cli.py imports everything it needs
from .reader import HSIReader
from .band_exporter import BandExporter
from .plotter import plot_spectra
from .calibration import Calibrator
from .utils import HSIError, CoordinateError
```

---

## Error Handling Architecture

```
User Input (CLI)
      ↓
Typer Validation (path exists, type hints)
      ↓
HSI Operation (might fail)
      ├─ CoordinateError (bounds check)
      ├─ HSIError (file read, calibration)
      └─ ValueError (normalization, band index)
      ↓
Try-Except in CLI Command
      ├─ Catch specific exception
      ├─ Format message with rich
      └─ Exit with code 1
      ↓
Terminal Output
      └─ "[red]Error:[/red] User-friendly message"
```

**Custom Exceptions (utils.py):**
```python
class HSIError(Exception):
    """Base exception for HSI operations."""

class CoordinateError(HSIError):
    """Invalid x,y coordinates."""
```

---

## Performance Considerations

### Memory Management

| Operation | Memory Required | Notes |
|-----------|-----------------|-------|
| Load 400×500×480 image | <1 MB | Memory-mapped, no data load |
| Load calibration frame | <1 MB | Same as above |
| Extract spectrum (480 values) | <4 KB | 480 × 8 bytes (float64) |
| Export band image (PNG) | ~10 MB | Temporary matplotlib buffer |

**Total RAM for typical use:** <50 MB (even with large files)

### Processing Time

| Operation | Typical Time | Bottleneck |
|-----------|--------------|-----------|
| Load HSI file | <100 ms | HDR parsing |
| Extract spectrum | <1 ms | SPy BilFile access |
| Apply calibration | <1 ms | Vector division |
| Export band (PNG) | 100-200 ms | Matplotlib rendering |
| Plot spectrum | 50-100 ms | Matplotlib rendering |

---

## Extensibility Points

### Adding New Export Formats

**For band images:**
```python
# In BandExporter.export()
if output_path.suffix == '.tif':
    # GeoTIFF export with spatial metadata
    rasterio.open(...).write(band_data)
```

**For spectra:**
```python
# In plotter.py
if output_format == 'csv':
    # CSV export: wavelength, intensity columns
    np.savetxt('spectrum.csv', np.column_stack([...]))
```

### Adding New CLI Commands

```python
# In cli.py
@app.command()
def analyze(
    file: Path = typer.Option(..., "--file"),
    metric: str = typer.Option("mean", "--metric")
):
    """Calculate spectral metrics (mean, std, entropy)."""
    reader = HSIReader(file)
    # Implementation
```

### Adding Advanced Visualization

```python
# New module: interactive.py
from plotly import graph_objects as go

def interactive_spectrum_picker():
    """Click on band image to extract spectrum."""
    # Plotly event handlers for Jupyter
```

---

## Deployment Considerations

### Docker Support (Future)
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY pyproject.toml ./
RUN pip install -e .
ENTRYPOINT ["hsi"]
```

### CI/CD Pipeline
```yaml
# .github/workflows/test.yml
- Run linting (ruff)
- Run type checking (mypy)
- Run tests (pytest + coverage)
- Build package (pip install -e .)
- Verify CLI works
```

### Distribution
```bash
# Build package
python -m build

# Publish to PyPI (optional)
twine upload dist/*

# Install from PyPI
pip install hsi-cli
```

---

## Security Model

### Input Validation
- **File Paths:** Validated by Typer `exists=True`
- **Coordinates:** Bounds-checked against image dimensions
- **Wavelengths:** Checked against available bands
- **Normalization Method:** Whitelist: {percentile, minmax, none}

### Data Protection
- **No Network:** All operations local
- **No Temporary Files:** Matplotlib writes directly to output
- **No User Secrets:** No API keys or credentials required

### Audit Trail
```python
# When using auto-detected calibration
rprint(f"[cyan]Using auto-detected calibration: {calib_file.name}[/cyan]")
# Helps user verify correct file was selected
```

---

## Testing Architecture

### Test Organization

```
tests/
├─ conftest.py                 # Shared fixtures
│  ├─ sample_hdr_path (test data)
│  ├─ sample_band (numpy array)
│  └─ sample_spectra (list)
├─ test_reader.py
│  ├─ TestHSIReader (class)
│  └─ test_* (methods)
├─ test_band_exporter.py
│  ├─ test_init_valid_data
│  ├─ test_auto_grid_spacing
│  ├─ test_export_with_grid
│  └─ test_export_png_svg_pdf
├─ test_calibration.py
│  └─ test_auto_detect_fallback
└─ test_plotter.py
   └─ test_plot_spectra_export
```

### Coverage Goals
- **Core Logic:** >90% (reader, band_exporter)
- **CLI:** >70% (harder to test, human interaction)
- **Utils:** 100% (validation functions)

### Integration Tests
```bash
# End-to-end test with real data
pytest tests/test_integration.py -v

# Tests actual HSI files if available
# Validates all pipelines together
```

---

## Future Architectural Changes

### Potential Improvements
1. **Async I/O** for batch processing
2. **Parallel Processing** for multi-band export
3. **Caching Layer** for repeated wavelength queries
4. **Plugin System** for custom normalizations
5. **Web Service** wrapper (FastAPI)

### API Stability
- Current: v1.0.0 (stable)
- Breaking changes require major version bump
- Deprecations warned 2 releases in advance
