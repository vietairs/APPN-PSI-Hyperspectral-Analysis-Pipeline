"""Tests for plotting module."""

import pytest
from pathlib import Path
import tempfile

from hsi_cli import HSIReader, plot_spectrum, plot_spectra


def test_plot_single_spectrum():
    """Test single spectrum plotting."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    spectrum = reader.get_spectrum(250, 200)

    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        output_path = Path(f.name)

    try:
        plot_spectrum(spectrum, output_path)
        assert output_path.exists()
        assert output_path.stat().st_size > 1000  # Should be sizable PNG
    finally:
        if output_path.exists():
            output_path.unlink()


def test_plot_multiple_spectra():
    """Test multiple spectra overlay plotting."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    spectra = reader.get_spectra_batch([(100, 100), (200, 200), (300, 300)])

    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        output_path = Path(f.name)

    try:
        plot_spectra(spectra, output_path)
        assert output_path.exists()
        assert output_path.stat().st_size > 1000
    finally:
        if output_path.exists():
            output_path.unlink()


def test_plot_svg_format():
    """Test SVG output format."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    spectrum = reader.get_spectrum(250, 200)

    with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as f:
        output_path = Path(f.name)

    try:
        plot_spectrum(spectrum, output_path)
        assert output_path.exists()
        assert output_path.suffix == '.svg'
    finally:
        if output_path.exists():
            output_path.unlink()
