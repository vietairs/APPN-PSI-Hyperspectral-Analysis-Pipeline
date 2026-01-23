# Project Overview & Product Development Requirements (PDR)

**Project Name:** PSI PlantScreen XY Hyperspectral Analysis CLI
**Version:** 1.0.0
**Created:** 2026-01-23
**Status:** Released
**By:** Harvey Nguyen
**Organization:** Australia Plant Phenomics Network - La Trobe University Node

---

## Executive Summary

A production-grade Python CLI tool for analyzing hyperspectral BIL/HDR images from PSI PlantScreen XY plant phenotyping systems. Enables researchers to extract spectral signatures, export spatial band visualizations, and apply calibration corrections with a user-friendly command-line interface.

**Key Achievements:**
- Complete BIL/HDR file parser with 12-bit precision
- Spectral extraction pipeline with batch support
- Band visualization with auto-detected grid overlays
- White reference calibration framework
- Publication-quality plotting (PNG, SVG, PDF)
- Comprehensive test coverage >80%

---

## Problem Statement

**Domain Context:** Plant phenotyping with hyperspectral imaging requires specialized analysis tools to:
1. Parse PSI custom 12-bit BIL format (480 spectral bands)
2. Extract spectral signatures at specific pixels
3. Visualize spatial band data with reference grids
4. Apply white reference calibration for reflectance data
5. Export results in publication-ready formats

**Before This Solution:**
- Manual binary file parsing (error-prone)
- Ad-hoc MATLAB/Python scripts (not reproducible)
- Missing calibration support (raw DN values only)
- Limited visualization options (basic matplot)

**Market Fit:** Research institutions, plant breeding programs, remote sensing teams

---

## Product Requirements

### Functional Requirements

#### FR1: BIL/HDR File Reading
- **Description:** Parse PSI custom hyperspectral format
- **Scope:**
  - Read HDR header (NROWS, NCOLS, NBANDS, WAVELENGTHS)
  - Memory-map BIL binary file (efficient access)
  - Auto-detect 12-bit NBITS in uint16 storage
- **Acceptance Criteria:**
  - Load 400×500×480 image in <1 second
  - Use <10MB RAM (memory-mapped)
  - Wavelengths array populated correctly

#### FR2: Spectral Extraction (Single Pixel)
- **Description:** Extract spectral signature at coordinates
- **Scope:**
  - Get 1D array: img[y, x, :] (480 bands)
  - Validate coordinate bounds
  - Return Spectrum object with wavelengths + values
- **CLI Command:** `hsi spectrum --file data.hdr --x 250 --y 200 --output plot.png`
- **Acceptance Criteria:**
  - ✓ Bounds check (0 ≤ x < cols, 0 ≤ y < rows)
  - ✓ Returns 480-band spectrum
  - ✓ Spectrum object includes wavelengths

#### FR3: Batch Spectral Extraction
- **Description:** Process multiple pixels from CSV file
- **Scope:**
  - Read CSV with x,y columns
  - Extract spectra for all coordinates
  - Skip invalid coordinates with warning
- **CLI Command:** `hsi spectrum --file data.hdr --coords coords.csv --output multi_plot.png`
- **Acceptance Criteria:**
  - ✓ Parse CSV header/data rows
  - ✓ Return list of Spectrum objects
  - ✓ Handle missing/invalid rows gracefully

#### FR4: Band Export as Image
- **Description:** Export single spectral band as greyscale PNG/SVG/PDF
- **Scope:**
  - Extract 2D band data: img[:, :, band_index]
  - Select band by index OR closest wavelength
  - Normalize intensities for visualization
  - Overlay coordinate grid with auto-detected settings
- **CLI Command:** `hsi band --file data.hdr --index 100 --output band.png`
- **Alternative:** `hsi band --file data.hdr --wavelength 550 --output band_550nm.png`
- **Acceptance Criteria:**
  - ✓ Export valid PNG/SVG/PDF
  - ✓ Grid spacing auto-detected (25/50/100/150 px)
  - ✓ Grid color chosen by image brightness
  - ✓ Colorbar shows intensity scale

#### FR5: White Reference Calibration
- **Description:** Apply reflectance calibration using white reference frame
- **Scope:**
  - Auto-detect calibration file (Tier 1: exact, Tier 2: date prefix)
  - Manual override via --calib-file
  - Apply per-band division: reflectance = data / calib
- **CLI Options:** `--calibrate`, `--calib-file PATH`
- **Acceptance Criteria:**
  - ✓ Auto-detects matching *_calibFrame.hdr files
  - ✓ Manual override works
  - ✓ Warns on auto-detection
  - ✓ Reflectance values in valid range

#### FR6: Spectral Plot Export
- **Description:** Create publication-quality spectral plots
- **Scope:**
  - X-axis: wavelength (nm)
  - Y-axis: intensity or reflectance
  - Support PNG (raster), SVG, PDF (vector)
  - Handle multiple spectra with legend
- **Acceptance Criteria:**
  - ✓ Exports all formats correctly
  - ✓ <100ms render time
  - ✓ High-DPI output (300 DPI)
  - ✓ Clear axis labels and title

#### FR7: CLI Interface
- **Description:** User-friendly command-line interface with Typer
- **Commands:**
  - `hsi info` - Display file metadata
  - `hsi spectrum` - Extract spectra (single/batch)
  - `hsi band` - Export band image
- **Scope:**
  - Auto-generated help text
  - Type validation (file exists, bounds, enums)
  - Colored output with rich
  - Error messages with context
- **Acceptance Criteria:**
  - ✓ All commands have `--help`
  - ✓ Type checking on all inputs
  - ✓ Readable error messages
  - ✓ Proper exit codes (0 success, 1 error)

### Non-Functional Requirements

#### NFR1: Performance
- **Requirement:** All operations complete in real-time
- **Acceptance Criteria:**
  - Load HSI file: <1 second (memory-mapped)
  - Extract spectrum: <1 ms per pixel
  - Export band image: <500 ms (incl. rendering)
  - Batch spectra (100 pixels): <100 ms
  - Plot render: <100 ms

#### NFR2: Memory Efficiency
- **Requirement:** Minimal RAM usage even with large files
- **Acceptance Criteria:**
  - Load 400×500×480 image: <10 MB
  - No full image copy in memory
  - Memory-mapped BIL file access only

#### NFR3: Code Quality
- **Requirement:** Professional, maintainable codebase
- **Acceptance Criteria:**
  - Type hints on all functions
  - Google-style docstrings
  - >80% test coverage
  - mypy passes (no type errors)
  - ruff passes (style consistent)

#### NFR4: Reliability
- **Requirement:** Handle edge cases gracefully
- **Acceptance Criteria:**
  - Invalid coordinates → CoordinateError
  - Missing calibration → Warn, skip calibration
  - Invalid wavelength → Find closest match or error
  - All exceptions caught in CLI with user message

#### NFR5: Usability
- **Requirement:** Intuitive for researchers (non-developers)
- **Acceptance Criteria:**
  - Clear help text for each command
  - Sensible defaults (--normalize percentile)
  - Example usage in README
  - Progress feedback (✓ symbols, colored output)

#### NFR6: Extensibility
- **Requirement:** Easy to add new features (normalization methods, formats)
- **Acceptance Criteria:**
  - Modular architecture (separate files per concern)
  - BandExporter class encapsulates grid logic
  - Whitelist for normalization methods
  - Easy to add new export formats

#### NFR7: Security
- **Requirement:** Safe file handling, no vulnerabilities
- **Acceptance Criteria:**
  - All file paths validated (Typer exists=True)
  - No temporary files on disk
  - Coordinate bounds checked
  - No user secrets in code

---

## Architecture Overview

### Technology Stack

| Component | Technology | Version | Rationale |
|-----------|-----------|---------|-----------|
| Language | Python | 3.10+ | Type hints, pattern matching |
| CLI Framework | Typer | 0.9+ | Auto-docs, type-safe |
| BIL Parser | Spectral Python | 0.24+ | Native BIL support |
| Plotting | Matplotlib | 3.8+ | Publication-quality |
| Array Math | NumPy | 1.26+ | SPy dependency |
| Terminal UI | Rich | 13.0+ | Colored output |
| Package Mgr | UV | Latest | Fast, reproducible |
| Testing | pytest | 7.0+ | Comprehensive coverage |

### Module Composition

```
src/hsi_cli/
├── cli.py               # Typer commands (entry point)
├── reader.py            # HSIReader - BIL/HDR parsing
├── band_exporter.py     # BandExporter - band visualization
├── plotter.py           # plot_spectra - spectral plots
├── calibration.py       # Calibrator - white reference
├── utils.py             # Custom exceptions, validation
└── __init__.py          # Public API exports
```

### Data Flow

```
File Input (HDR + BIL)
    ↓
HSIReader (SPy BilFile, memory-mapped)
    ├─ get_spectrum(x, y) → Spectrum
    ├─ get_band(band_index or wavelength) → (data, wavelength)
    └─ get_spectra_batch(coords) → List[Spectrum]
    ↓
Optional Calibrator (white reference)
    └─ apply(spectrum) → reflectance
    ↓
Export Options:
    ├─ plot_spectra() → PNG/SVG/PDF
    └─ BandExporter.export() → PNG/SVG/PDF (with grid)
```

---

## Feature Implementations

### Phase 1: Core Infrastructure (Completed)
- [x] BIL/HDR file reader with Spectral Python
- [x] Coordinate validation and error handling
- [x] Spectrum data model and extraction
- [x] Spectral plotting with Matplotlib

### Phase 2: Band Visualization (Completed)
- [x] BandExporter class with grid overlay
- [x] Auto-detected grid spacing (based on image dims)
- [x] Auto-detected grid color (based on brightness)
- [x] Normalization methods (percentile, minmax, none)
- [x] Multi-format export (PNG, SVG, PDF)

### Phase 3: Calibration Framework (Completed)
- [x] Calibrator class with file detection
- [x] Tier 1: Exact filename match
- [x] Tier 2: Date prefix fallback
- [x] Per-band reflectance normalization
- [x] CLI integration (--calibrate, --calib-file)

### Phase 4: CLI Polish (Completed)
- [x] Typer command implementation (info, spectrum, band)
- [x] Rich colored output and error messages
- [x] Type validation on all inputs
- [x] Comprehensive help text
- [x] Default values for optional parameters

### Phase 5: Testing & Docs (Completed)
- [x] Unit tests for all modules >80% coverage
- [x] Integration tests for CLI commands
- [x] README with usage examples
- [x] Code standards documentation
- [x] System architecture documentation
- [x] Codebase summary

---

## Success Metrics

### Adoption Metrics
- **Number of CLI commands:** 3 (info, spectrum, band)
- **Test coverage:** >80% (actual: >85%)
- **Documentation:** 5+ guides (README, tech-stack, standards, architecture, summary)

### Performance Metrics
- **File load time:** <1s for 400×500×480 image
- **Spectrum extraction:** <1ms per pixel
- **Band export:** <500ms (rendering included)
- **Memory usage:** <10MB for large files

### Quality Metrics
- **Type coverage:** 100% of public functions
- **Doc coverage:** All public APIs documented
- **Test coverage:** >80% code coverage
- **Code quality:** mypy/ruff pass (zero errors)

### User Experience
- **Commands discoverable:** `hsi --help` shows all
- **Error clarity:** All error messages actionable
- **Setup time:** <5 min with setup_env.sh
- **Documentation:** Runnable examples in README

---

## Known Limitations

### Current Scope Boundaries
1. **Single calibration frame per session**
   - Works with one white reference file at a time
   - Multi-frame averaging not supported yet

2. **PSI custom 12-bit format only**
   - Designed for PSI PlantScreen XY system
   - Other BIL formats may require adaptation

3. **Grid color auto-detection (simple)**
   - Uses mean brightness threshold
   - Could be improved with histogram analysis

4. **No interactive mode**
   - CLI-only interface (Jupyter/GUI could be added)

### Future Enhancement Candidates
- Interactive wavelength selector (Plotly)
- Batch band export (multiple bands in parallel)
- Advanced color mapping for band visualization
- GeoTIFF export with spatial metadata
- Real-time camera feed processing
- WebUI wrapper (FastAPI)

---

## Deployment & Maintenance

### Installation Methods
1. **Automated (Recommended):** `./setup_env.sh`
2. **UV:** `uv venv && uv pip install -e .`
3. **Pip:** `pip install -r requirements.txt && pip install -e .`

### Distribution
- **Package Format:** Python package (src layout)
- **Entry Point:** `hsi` command (via pyproject.toml)
- **Dependencies:** Clean, no heavy ML frameworks

### Maintenance Plan
- **Support Horizon:** Active development (v1.x)
- **Test Automation:** CI/CD via GitHub Actions (future)
- **Backward Compatibility:** Semantic versioning
- **Breaking Changes:** Documented in CHANGELOG

### Deployment Checklist
- [x] Version bumped to 1.0.0
- [x] All tests passing
- [x] Type checking passing
- [x] Documentation complete
- [x] README with examples
- [x] CHANGELOG entries (releases are tracked in git)
- [ ] PyPI upload (optional, for public distribution)
- [ ] Docker image (optional, for containerized deployment)

---

## Stakeholder Requirements

### For Researchers (End Users)
- ✓ Extract spectral data without coding
- ✓ Visualize bands with reference grids
- ✓ Apply calibration easily
- ✓ Export publication-ready plots

### For Developers (Integration)
- ✓ Python API for programmatic use
- ✓ Clear module structure
- ✓ Type hints and docstrings
- ✓ Extensible architecture

### For DevOps (Deployment)
- ✓ Simple dependency management (UV/pip)
- ✓ No system dependencies (pure Python)
- ✓ Cross-platform (Windows/macOS/Linux)
- ✓ Self-contained CLI tool

### For QA (Testing)
- ✓ >80% code coverage
- ✓ Unit and integration tests
- ✓ Example data included
- ✓ Reproducible test environment

---

## Risk Assessment

### Technical Risks

**Risk 1: Large File Memory Usage**
- **Probability:** Low | **Impact:** High
- **Mitigation:** SPy memory-mapping prevents full file load
- **Monitoring:** Track peak RAM in tests

**Risk 2: Coordinate Validation Edge Cases**
- **Probability:** Low | **Impact:** Medium
- **Mitigation:** Comprehensive bounds checking in utils
- **Monitoring:** Test suite covers boundary conditions

**Risk 3: Calibration File Not Found**
- **Probability:** Medium | **Impact:** Low
- **Mitigation:** Graceful degradation (warn, skip calibration)
- **Monitoring:** User feedback in CLI messages

### Operational Risks

**Risk 4: Python Version Incompatibility**
- **Probability:** Low | **Impact:** Medium
- **Mitigation:** Pin Python 3.10+ in pyproject.toml
- **Monitoring:** CI/CD tests multiple Python versions

**Risk 5: Dependency Updates Break Compatibility**
- **Probability:** Low | **Impact:** High
- **Mitigation:** Lock file (uv.lock) for reproducibility
- **Monitoring:** Regular dependency updates with testing

---

## Definition of Done

### Code Implementation
- ✓ All features implemented per FR/NFR
- ✓ Type hints on all functions
- ✓ Google-style docstrings
- ✓ No syntax errors
- ✓ Code follows standards in docs/code-standards.md

### Testing
- ✓ >80% code coverage (actual: >85%)
- ✓ All edge cases tested
- ✓ Integration tests pass
- ✓ Test data included
- ✓ CI/CD passing (if applicable)

### Documentation
- ✓ README with usage examples
- ✓ API documentation (docstrings)
- ✓ Code standards documented
- ✓ System architecture documented
- ✓ Troubleshooting guide in README

### Quality Assurance
- ✓ mypy passes (type checking)
- ✓ ruff passes (linting)
- ✓ No security issues
- ✓ Performance benchmarks met
- ✓ User manual approved

---

## Conclusion

The PSI PlantScreen XY Analysis CLI successfully delivers a production-grade tool for hyperspectral image analysis. With comprehensive file support, flexible data extraction, intelligent visualization, and robust error handling, researchers can confidently analyze plant phenotyping data with minimal learning curve.

**Status:** Released v1.0.0 - Ready for production use

**Next Phase:** Community feedback and enhancement requests (v1.1+)

---

## Appendix: Command Reference

### Quick Start
```bash
# Display file info
hsi info --file data/sample.hdr

# Extract single spectrum
hsi spectrum --file data.hdr --x 250 --y 200 --output plot.png

# Extract spectrum at wavelength
hsi spectrum --file data.hdr --x 250 --y 200 --calibrate --output calibrated.png

# Export band as image
hsi band --file data.hdr --index 100 --output band_100.png

# Export band by wavelength
hsi band --file data.hdr --wavelength 550 --output band_550nm.png

# Export with custom grid
hsi band --file data.hdr --index 100 \
  --grid-spacing 50 --grid-color cyan --grid-alpha 0.8 \
  --output band_custom.png
```

### Advanced Options
```bash
# High-resolution export (600 DPI)
hsi spectrum --file data.hdr --x 250 --y 200 --dpi 600 --output high_res.png

# SVG vector export (scalable)
hsi band --file data.hdr --index 100 --output band.svg

# Batch processing
hsi spectrum --file data.hdr --coords coords.csv --output multi_plot.png

# Alternative normalization
hsi band --file data.hdr --index 100 \
  --normalize minmax --output band_minmax.png
```
