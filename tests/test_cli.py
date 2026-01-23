"""Tests for CLI commands."""

import pytest
from pathlib import Path
from typer.testing import CliRunner
import tempfile

from hsi_cli.cli import app

runner = CliRunner()


def test_cli_help():
    """Test CLI help command."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Hyperspectral Image Analysis CLI" in result.output


def test_info_command():
    """Test info command with valid file."""
    result = runner.invoke(app, [
        "info",
        "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr"
    ])
    assert result.exit_code == 0
    assert "400 × 500 × 480" in result.output
    assert "349.50 - 899.88 nm" in result.output


def test_info_command_missing_file():
    """Test info command with missing file."""
    result = runner.invoke(app, [
        "info",
        "--file", "nonexistent.hdr"
    ])
    assert result.exit_code == 2  # Typer validation error
    assert "does not exist" in result.output


def test_spectrum_command_single_pixel():
    """Test spectrum command with single pixel."""
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        output_path = Path(f.name)

    try:
        result = runner.invoke(app, [
            "spectrum",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--x", "250",
            "--y", "200",
            "--output", str(output_path)
        ])

        assert result.exit_code == 0
        assert "Extracting 1 spectrum" in result.output
        assert "✓ (250, 200)" in result.output
        assert f"✓ Saved plot to {output_path}" in result.output
        assert output_path.exists()
        assert output_path.stat().st_size > 1000

    finally:
        if output_path.exists():
            output_path.unlink()


def test_spectrum_command_batch():
    """Test spectrum command with batch coordinates from CSV."""
    # Create temp CSV file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        csv_path = Path(f.name)
        f.write("x,y\n")
        f.write("100,100\n")
        f.write("200,200\n")
        f.write("300,300\n")

    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        output_path = Path(f.name)

    try:
        result = runner.invoke(app, [
            "spectrum",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--coords", str(csv_path),
            "--output", str(output_path)
        ])

        assert result.exit_code == 0
        assert "Extracting 3 spectrum" in result.output
        assert "✓ (100, 100)" in result.output
        assert "✓ (200, 200)" in result.output
        assert "✓ (300, 300)" in result.output
        assert output_path.exists()

    finally:
        if csv_path.exists():
            csv_path.unlink()
        if output_path.exists():
            output_path.unlink()


def test_spectrum_command_svg_output():
    """Test spectrum command with SVG output format."""
    with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as f:
        output_path = Path(f.name)

    try:
        result = runner.invoke(app, [
            "spectrum",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--x", "250",
            "--y", "200",
            "--output", str(output_path)
        ])

        assert result.exit_code == 0
        assert output_path.exists()
        assert output_path.suffix == '.svg'

    finally:
        if output_path.exists():
            output_path.unlink()


def test_spectrum_command_out_of_bounds():
    """Test spectrum command with out-of-bounds coordinates."""
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        output_path = Path(f.name)

    try:
        result = runner.invoke(app, [
            "spectrum",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--x", "1000",  # Out of bounds
            "--y", "1000",
            "--output", str(output_path)
        ])

        assert result.exit_code == 1
        assert "Error" in result.output

    finally:
        if output_path.exists():
            output_path.unlink()


def test_spectrum_command_missing_coordinates():
    """Test spectrum command without coordinates."""
    result = runner.invoke(app, [
        "spectrum",
        "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
        "--output", "test.png"
    ])

    assert result.exit_code == 1
    assert "Error" in result.output
    assert "Must specify either --x/--y or --coords" in result.output


def test_spectrum_command_with_calibration():
    """Test spectrum command with calibration flag (no calib file)."""
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        output_path = Path(f.name)

    try:
        result = runner.invoke(app, [
            "spectrum",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--x", "250",
            "--y", "200",
            "--calibrate",
            "--output", str(output_path)
        ])

        # Should still succeed even without calib file (just warns)
        assert result.exit_code == 0
        assert output_path.exists()

    finally:
        if output_path.exists():
            output_path.unlink()


def test_spectrum_command_custom_dpi():
    """Test spectrum command with custom DPI."""
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        output_path = Path(f.name)

    try:
        result = runner.invoke(app, [
            "spectrum",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--x", "250",
            "--y", "200",
            "--output", str(output_path),
            "--dpi", "600"
        ])

        assert result.exit_code == 0
        assert output_path.exists()

    finally:
        if output_path.exists():
            output_path.unlink()
