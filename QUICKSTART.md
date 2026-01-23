# Quick Start Guide

Get started with the Hyperspectral Image Analysis CLI in 5 minutes.

## 1. Setup (One-time)

**Option A: Automated (Recommended)**

```bash
./setup_env.sh
source .venv/bin/activate
```

**Option B: Manual with UV (Fast)**

```bash
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```

**Option C: Manual with Pip (Standard)**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
```

## 2. Verify Installation

```bash
# Check CLI is available
hsi --help

# Should show:
# Usage: hsi [OPTIONS] COMMAND [ARGS]...
# Commands:
#   info       Display HSI file information
#   spectrum   Extract and plot spectral signature
```

## 3. Test with Sample Data

```bash
# Show file information
hsi info --file data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr

# Extract single pixel spectrum
hsi spectrum \
  --file data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr \
  --x 250 \
  --y 200 \
  --output my_spectrum.png

# Open the generated plot
open my_spectrum.png  # macOS
# or
xdg-open my_spectrum.png  # Linux
```

## 4. Batch Processing Example

Create a CSV file with coordinates:

```bash
cat > my_coords.csv << EOF
x,y
100,100
200,200
300,300
EOF
```

Process all pixels:

```bash
hsi spectrum \
  --file data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr \
  --coords my_coords.csv \
  --output batch_spectra.png
```

## 5. Python API Example

```python
# Create a Python script: analyze.py
from hsi_cli import HSIReader, plot_spectra

# Open image
reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')

# Get info
print(f"Image shape: {reader.shape}")
print(f"Wavelength range: {reader.wavelengths[0]:.1f} - {reader.wavelengths[-1]:.1f} nm")

# Extract spectra
coords = [(100, 100), (250, 200), (400, 300)]
spectra = reader.get_spectra_batch(coords)

# Plot
plot_spectra(spectra, 'analysis_output.png')
print("Done! Check analysis_output.png")
```

Run it:

```bash
python analyze.py
```

## Calibration

### Auto-Detection (Recommended)

Calibration files are automatically detected using two strategies:

1. **Exact match**: `{data_file_stem}_calibFrame.hdr`
2. **Date prefix**: Converts `YYYYMMDD` → `YYYY-MM-DD`, matches `{YYYY-MM-DD}*_calibFrame.hdr`

```bash
# Auto-detect calibration
hsi spectrum --file 20240215_sample.hdr --x 100 --y 100 --calibrate --output plot.png
```

### Manual Override

Specify calibration file explicitly:

```bash
hsi spectrum --file data.hdr \
  --calib-file custom_calib.hdr \
  --x 100 --y 100 \
  --calibrate \
  --output plot.png
```

### Check Calibration Status

```bash
hsi info --file data.hdr
# Shows: Calibration File | Available / Not found
```

## Common Commands Reference

```bash
# File info
hsi info --file <HDR_FILE>

# Single pixel
hsi spectrum --file <HDR_FILE> --x <X> --y <Y> --output <OUTPUT.png>

# Batch from CSV
hsi spectrum --file <HDR_FILE> --coords <CSV_FILE> --output <OUTPUT.png>

# With calibration (if _calibFrame.hdr exists)
hsi spectrum --file <HDR_FILE> --x <X> --y <Y> --calibrate --output <OUTPUT.png>

# With manual calibration file
hsi spectrum --file <HDR_FILE> --calib-file <CALIB_HDR> --x <X> --y <Y> --calibrate --output <OUTPUT.png>

# High-resolution output
hsi spectrum --file <HDR_FILE> --x <X> --y <Y> --output plot.png --dpi 600

# Vector format (SVG)
hsi spectrum --file <HDR_FILE> --x <X> --y <Y> --output plot.svg
```

## Troubleshooting

**Problem:** `hsi: command not found`
- **Solution:** Make sure virtual environment is activated: `source .venv/bin/activate`

**Problem:** `FileNotFoundError: HDR file not found`
- **Solution:** Check file path is correct, use absolute paths if needed

**Problem:** `CoordinateError: out of bounds`
- **Solution:** Use `hsi info --file <HDR>` to see image dimensions, ensure x < width and y < height

## Next Steps

- Read full [README.md](README.md) for all features
- Check [examples/](examples/) directory for sample plots
- Run tests: `pytest -v`
- Review implementation plan: [plans/260123-0740-hyperspectral-cli/plan.md](plans/260123-0740-hyperspectral-cli/plan.md)
