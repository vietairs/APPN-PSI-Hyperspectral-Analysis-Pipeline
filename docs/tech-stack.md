# Tech Stack: Hyperspectral Image Analysis CLI

**Created:** 2026-01-23 | **Project:** PSI PlantScreen XY Analysis Tool
**By:** Harvey Nguyen
**Organization:** Australia Plant Phenomics Network - La Trobe University Node

---

## Stack Overview

| Category | Choice | Version | Justification |
|----------|--------|---------|---------------|
| Runtime | Python | 3.10+ | Type hints, match statement |
| Package Mgr | UV | Latest | 10-100x faster than pip |
| CLI | Typer | 0.9+ | Type hints + auto docs |
| HSI Reader | Spectral Python | 0.24+ | Native BIL, 12-bit auto-detect |
| Plotting | Matplotlib | 3.8+ | Publication-quality, headless |
| Arrays | NumPy | 1.26+ | SPy dependency |
| Interactive | Plotly (optional) | 5.x | HTML export for exploration |

---

## Core Dependencies

### Spectral Python (SPy)
- Native BIL support via `BilFile` class
- Auto-detects 12-bit NBITS (padded 16-bit storage)
- Memory-mapped access for 183MB+ files
- Direct wavelength metadata extraction

```python
import spectral.io.envi as envi
img = envi.open('file.hdr', 'file.bil')
spectrum = img[y, x, :]  # 480 bands
wavelengths = img.metadata['wavelength']
```

### Typer
- Modern type hints → auto-generated docs
- Built on Click ecosystem
- Shell completions (Bash/Zsh/Fish)
- Rejected: Click (verbose), Argparse (poor DX)

### Matplotlib
- SVG/PDF/PNG export
- <100ms render for spectral curves
- Headless operation for CI/CD

### UV
- Rust-based, replaces pip+virtualenv+pyenv
- Lock files for reproducibility

---

## pyproject.toml

```toml
[project]
requires-python = ">=3.10"
dependencies = [
    "spectral>=0.24",
    "typer>=0.9",
    "matplotlib>=3.8",
    "numpy>=1.26",
]

[project.optional-dependencies]
interactive = ["plotly>=5.0"]
dev = ["pytest>=7.0", "pytest-cov>=4.0"]
```

---

## Architecture

```
.hdr + .bil → SPy envi.open() → BilFile (memmap) → img[y,x,:] → numpy array
```

**CLI Commands:**
```bash
hsi-cli spectrum --file data.hdr --x 100 --y 200 --output plot.png
hsi-cli info --file data.hdr
```

**Module Structure:**
```
src/
├── cli.py              # Typer commands
├── reader.py           # SPy wrapper (BIL/HDR parsing)
├── plotter.py          # Matplotlib spectral plots
├── band_exporter.py    # Band image export with grid overlay
├── calibration.py      # Calibration frame handling
└── utils.py            # Validation, errors
```

---

## Quick Start

```bash
pip install uv
uv venv && source .venv/bin/activate
uv pip install spectral typer matplotlib numpy
python -c "import spectral; print(spectral.__version__)"
```

---

## Notes

- **12-bit:** SPy auto-handles; normalize with `value / 4095.0`
- **Memory:** SPy memmap safe for large files
- **Validation:** Check .hdr exists before .bil load
- **No network:** All operations local

---

## References

- [Spectral Python](http://www.spectralpython.net/)
- [Typer](https://typer.tiangolo.com/)
- [UV](https://docs.astral.sh/uv/)
- Research: `plans/reports/researcher-260123-0726-*.md`
