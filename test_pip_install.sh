#!/bin/bash
# Test traditional pip installation in temp directory

TEMP_VENV="/tmp/test_hsi_venv"

echo "Testing traditional pip installation..."
echo ""

# Clean up any existing test venv
rm -rf "$TEMP_VENV"

# Create venv
python3 -m venv "$TEMP_VENV"

# Activate
source "$TEMP_VENV/bin/activate"

# Install from requirements
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

# Verify imports
python -c "import spectral; import typer; import matplotlib; import numpy; print('✓ All imports successful')"

# Cleanup
deactivate
rm -rf "$TEMP_VENV"

echo "✓ Traditional pip installation works!"
