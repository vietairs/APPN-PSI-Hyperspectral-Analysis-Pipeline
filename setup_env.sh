#!/bin/bash
# Setup script for virtual environment

ENV_DIR=".venv"

# Create virtual environment using UV
uv "$ENV_DIR" > /dev/null 2>&1 || uv venv

# Install dependencies
uv pip install -e ".[dev]"

# Verify installation
./"$ENV_DIR"/bin/python -c "import spectral; import typer; import matplotlib; print('✓ All dependencies installed')"

echo "Setup complete! Virtual environment created at $ENV_DIR"
