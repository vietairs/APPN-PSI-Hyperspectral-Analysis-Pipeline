"""Tests for BIL/HDR reader module."""

import pytest
import numpy as np
from pathlib import Path

from hsi_cli import HSIReader, CoordinateError, FileNotFoundError


def test_reader_init():
    """Test HSIReader initialization with valid file."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    assert reader.hdr_path.exists()
    assert reader.bil_path.exists()


def test_reader_shape():
    """Test image shape retrieval."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    rows, cols, bands = reader.shape
    assert rows == 400
    assert cols == 500
    assert bands == 480


def test_reader_wavelengths():
    """Test wavelength extraction."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    wl = reader.wavelengths
    assert len(wl) == 480
    assert wl[0] == pytest.approx(349.5, abs=0.1)
    assert wl[-1] == pytest.approx(899.88, abs=0.1)


def test_get_spectrum():
    """Test single pixel spectrum extraction."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    spectrum = reader.get_spectrum(x=250, y=200)

    assert spectrum.x == 250
    assert spectrum.y == 200
    assert len(spectrum.values) == 480
    assert len(spectrum.wavelengths) == 480
    assert not spectrum.calibrated


def test_get_spectrum_bounds():
    """Test coordinate bounds validation."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')

    # Valid coordinates
    reader.get_spectrum(0, 0)
    reader.get_spectrum(499, 399)

    # Invalid coordinates
    with pytest.raises(CoordinateError):
        reader.get_spectrum(-1, 0)

    with pytest.raises(CoordinateError):
        reader.get_spectrum(0, -1)

    with pytest.raises(CoordinateError):
        reader.get_spectrum(500, 0)

    with pytest.raises(CoordinateError):
        reader.get_spectrum(0, 400)


def test_get_spectra_batch():
    """Test batch spectrum extraction."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')

    coords = [(100, 100), (200, 200), (300, 300)]
    spectra = reader.get_spectra_batch(coords)

    assert len(spectra) == 3
    assert spectra[0].x == 100
    assert spectra[1].y == 200
    assert spectra[2].x == 300


def test_reader_nonexistent_file():
    """Test error handling for missing files."""
    with pytest.raises(FileNotFoundError):
        HSIReader('nonexistent.hdr')
