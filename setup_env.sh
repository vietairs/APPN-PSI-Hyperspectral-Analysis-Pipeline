#!/bin/bash
# Setup script for virtual environment
# Supports both UV (faster) and traditional pip workflows

ENV_DIR=".venv"

echo "=== Hyperspectral CLI Setup ==="
echo ""

# Check if UV is available
if command -v uv &> /dev/null; then
    echo "✓ UV detected - using fast installation"

    # Create virtual environment using UV
    uv venv "$ENV_DIR"

    # Install dependencies
    uv pip install -e ".[dev]"
else
    echo "ℹ UV not found - using traditional pip (slower)"
    echo "  Tip: Install UV for 10-100x faster installs: https://github.com/astral-sh/uv"
    echo ""

    # Create virtual environment using standard Python
    python3 -m venv "$ENV_DIR"

    # Activate and install
    source "$ENV_DIR/bin/activate"
    pip install --upgrade pip
    pip install -r requirements-dev.txt
    pip install -e .
fi

# Verify installation
echo ""
echo "Verifying installation..."
./"$ENV_DIR"/bin/python -c "import spectral; import typer; import matplotlib; print('✓ All dependencies installed successfully')"

echo ""
echo "=== Setup Complete! ==="
echo ""
echo "Virtual environment created at: $ENV_DIR"
echo ""
echo "To activate:"
echo "  source $ENV_DIR/bin/activate"
echo ""
echo "To get started:"
echo "  hsi --help"
