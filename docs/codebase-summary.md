# Codebase Summary: PSI PlantScreen XY Analysis CLI

**Last Updated:** 2026-01-23 | **Version:** 1.0.0 | **Focus:** Hyperspectral Image Analysis
**By:** Harvey Nguyen
**Year:** 2026
**Organization:** Australia Plant Phenomics Network - La Trobe University Node

---

## Project Overview

A Python CLI tool for analyzing hyperspectral BIL/HDR images from PSI PlantScreen XY plant phenotyping system. Provides spectral extraction, band visualization, and optional calibration support with publication-quality plotting.

**Key Metrics:**
- Total Files: 24
- Core Modules: 6
- Test Coverage: Unit tests for reader, calibration, plotter, band exporter
- Primary Language: Python 3.10+
- CLI Framework: Typer

---

## Core Architecture

### Module Dependency Graph

```
cli.py (entry point)
├── reader.py (HSIReader - BIL/HDR parsing)
│   └── Spectral Python (SPy) BilFile wrapper
├── band_exporter.py (BandExporter - band image export)
│   └── Matplotlib visualization
├── plotter.py (plot_spectra - spectral plots)
│   └── Matplotlib visualization
├── calibration.py (Calibrator - white reference)
│   └── reader.py (uses HSIReader)
└── utils.py (validation & errors)
```

### Data Flow

**Band Export Pipeline:**
```
HSI File (.hdr + .bil)
    ↓
HSIReader.get_band(band_index or wavelength)
    ↓
Raw band data (2D numpy array)
    ├─ [if calibrate] → Calibrator.apply() → reflectance values
    └─ [else] → raw DN values
    ↓
BandExporter(band_data, wavelength, band_index)
    ├─ _normalize() → percentile/minmax/none
    ├─ _auto_grid_spacing() → optimal grid pixels
    ├─ _auto_grid_color() → bright/dark based color
    └─ export() → PNG/SVG/PDF with grid overlay
```

**Spectrum Extract Pipeline:**
```
HSI File (.hdr + .bil)
    ↓
HSIReader.get_spectrum(x, y)
    ├─ Validates coordinates
    ├─ Extracts 1D array: img[y, x, :]
    ├─ [if calibrate] → Calibrator.apply() → reflectance
    └─ Returns Spectrum object
    ↓
plot_spectra() → Matplotlib → PNG/SVG/PDF
```

---

## Module Reference

### 1. **reader.py** - BIL/HDR Parser
**Responsibility:** Parse PSI custom format, provide array access, metadata extraction

**Class: HSIReader**
- Constructor: `HSIReader(hdr_path: Path | str)`
- Properties:
  - `shape`: (rows, cols, bands) tuple
  - `wavelengths`: List of wavelengths in nm (480 bands)
  - `metadata`: Dict with NBITS, GAIN, INTEGRATIONTIME, etc.
  - `hdr_path`: Path to header file

- Methods:
  - `get_spectrum(x, y, calibrate=False, calibrator=None)` → Spectrum object
  - `get_spectra_batch(coords_list, calibrate=False, calibrator=None)` → List[Spectrum]
  - `get_band(band_index=None, wavelength=None, calibrate=False, calibrator=None)` → (band_data, wavelength, calibrated)

**Internal:**
- Memory-mapped access via Spectral Python BilFile
- 12-bit values in uint16 container (auto-normalized to 0-4095 range)

---

### 2. **band_exporter.py** - Band Image Export
**Responsibility:** Convert 2D band to publication-quality PNG/SVG/PDF with grid overlay

**Class: BandExporter**
- Constructor: `BandExporter(band_data: ndarray, wavelength: float, band_index: int, calibrated: bool=False)`
- Methods:
  - `export(output_path, grid=True, grid_spacing=None, grid_color='auto', grid_alpha=0.7, normalize='percentile', colorbar=True, dpi=150)`

- Private Methods:
  - `_auto_grid_spacing()` → Calculates optimal grid based on image dims (25/50/100/150 px)
  - `_auto_grid_color(normalized_data)` → Returns 'cyan'/'yellow'/'black' based on mean brightness
  - `_normalize(data, method='percentile', percentile_low=2.0, percentile_high=98.0)` → 0-1 normalized array

**Features:**
- Auto-detects grid color based on image brightness
- Percentile-based normalization for robust contrast
- Colorbar shows intensity (reflectance if calibrated)
- Supports PNG, SVG, PDF formats via Matplotlib backend
- Grid overlay with configurable spacing, color, transparency

---

### 3. **plotter.py** - Spectral Plot Export
**Responsibility:** Plot spectral curves with wavelength axis

**Function: plot_spectra(spectra_list, output_path, dpi=300)**
- Accepts list of Spectrum objects
- X-axis: Wavelength (nm)
- Y-axis: Intensity / Reflectance
- Exports PNG, SVG, or PDF based on extension
- Handles multiple spectra with legend

---

### 4. **calibration.py** - Calibration Support
**Responsibility:** White reference calibration frame handling

**Class: Calibrator**
- Constructor: `Calibrator(calib_path: Path)`
- Class Methods:
  - `from_data_file(data_hdr_path)` → Auto-detects calibration frame using fallback strategy

- Properties:
  - `is_available`: Boolean (checks file exists and readable)

- Methods:
  - `apply(spectrum, reader)` → Applies white reference normalization

**Calibration Strategy:**
- Tier 1: Exact match `{data_stem}_calibFrame.hdr`
- Tier 2: Date prefix `{YYYY-MM-DD}*_calibFrame.hdr`
- Returns None if neither found; warns on auto-detection

---

### 5. **cli.py** - Typer Command Interface
**Responsibility:** Command-line interface with argument validation

**Commands:**

#### `info`
Display file metadata
```bash
hsi info --file data.hdr
```

#### `spectrum`
Extract spectral signature(s)
```bash
hsi spectrum --file data.hdr --x 250 --y 200 --output plot.png
hsi spectrum --file data.hdr --coords coords.csv --output multi.png
```

#### `band`
Export band as image with grid
```bash
hsi band --file data.hdr --index 100 --output band.png
hsi band --file data.hdr --wavelength 550 --output band_550nm.png
```

**Band Command Options:**
- `--index INT` or `--wavelength FLOAT` (exactly one required)
- `--grid/--no-grid` (default: on)
- `--grid-spacing INT` (auto-detect if None)
- `--grid-color {auto|cyan|yellow|white|black}` (default: auto)
- `--normalize {percentile|minmax|none}` (default: percentile)
- `--colorbar/--no-colorbar` (default: on)
- `--dpi INT` (default: 150)
- `--calibrate/--no-calibrate` (default: off)
- `--calib-file PATH` (manual override)

---

### 6. **utils.py** - Validation & Errors
**Responsibility:** Custom exceptions and coordinate validation

**Exceptions:**
- `HSIError`: Base exception for HSI operations
- `CoordinateError`: Invalid x,y coordinates

**Functions:**
- `validate_coordinates(x, y, rows, cols)` → Raises CoordinateError if out of bounds

---

## File Format Details

### HDR Header Structure (PSI Custom)
```
BYTEORDER I                  # Intel byte order (little-endian)
LAYOUT BIL                   # Band Interleaved by Line
NROWS 400                    # Image height in pixels
NCOLS 500                    # Image width in pixels
NBANDS 480                   # Number of spectral bands
NBITS 12                     # 12-bit per sample (stored in uint16)
WAVELENGTHS                  # Start of wavelength list
349.50
350.66
...
899.88
WAVELENGTHS_END
```

### BIL Binary Format
- **Encoding:** Band Interleaved by Line
- **Data Type:** uint16 (16-bit unsigned)
- **Bit Depth:** 12-bit (max value 4095, padded to 16-bit)
- **Size Calculation:** NROWS × NCOLS × NBANDS × 2 bytes
- **Access Pattern:** img[y, x, band] via SPy BilFile memory-mapping

---

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| spectral | 0.24+ | Native BIL parsing, memory-mapping |
| typer | 0.9+ | CLI framework with auto-docs |
| matplotlib | 3.8+ | Band image and spectral plot export |
| numpy | 1.26+ | Array operations, normalization |
| rich | Latest | Terminal output formatting |
| pytest | 7.0+ | Unit testing (dev only) |
| pytest-cov | 4.0+ | Coverage reporting (dev only) |

---

## Testing

**Test Files:**
- `tests/test_reader.py` - HSIReader integration tests
- `tests/test_calibration.py` - Calibration frame detection
- `tests/test_plotter.py` - Plot export validation
- `tests/test_band_exporter.py` - Band image export (grid, normalization, colors)

**Run Tests:**
```bash
pytest -v --cov=src/hsi_cli --cov-report=term-missing
```

---

## Security Considerations

- **File Path Validation:** All HDR/BIL paths validated via Typer `exists=True`
- **Memory Safety:** SPy uses memory-mapping (safe for large files)
- **No Network:** All operations local, no remote dependencies
- **Coordinate Bounds:** Validated against image dimensions
- **Calibration Auto-Detection:** Logs which file selected

---

## Performance Characteristics

| Operation | Typical Time | Notes |
|-----------|--------------|-------|
| Load 400×500×480 image | <1ms | Memory-mapped, no data load |
| Extract single pixel spectrum | <1ms | Efficient memory-mapped access |
| Extract 100 pixels (batch) | <50ms | Vectorized coordinate access |
| Export band image (PNG) | 100-200ms | Matplotlib rendering |
| Export spectrum plot (PNG) | 50-100ms | Simple line plot |
| Apply calibration | <1ms | Vectorized operation |

**Memory Usage:** <10MB for 400×500×480 image (memory-mapped BIL file)

---

## Known Limitations & Future Enhancements

**Current Limitations:**
- Grid color auto-detection uses simple mean brightness (could be improved with histogram analysis)
- No support for other BIL variants (PSI custom 12-bit only)
- Single calibration file per data file (no multi-frame averaging)

**Potential Enhancements:**
- Interactive wavelength picker (Plotly integration)
- Batch band export (multiple bands to separate files)
- Advanced auto-white-balance for grid color
- GeoTIFF export with spatial metadata
- Real-time streaming for camera feeds
