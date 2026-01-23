"""Tests for calibration module."""

import pytest
import numpy as np
from pathlib import Path
import warnings

from hsi_cli import Calibrator, HSIReader
from hsi_cli.utils import find_calibration_file, _normalize_date_to_iso


def test_calibrator_not_found():
    """Test calibrator when no calibration file exists."""
    calib = Calibrator.from_data_file('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')
    assert calib is None


def test_calibrator_unavailable():
    """Test calibrator availability check."""
    calib = Calibrator(None)
    assert not calib.is_available


def test_reader_calibration_warning():
    """Test that reader warns when calibration requested but unavailable."""
    reader = HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')

    with pytest.warns(UserWarning, match="no calibration file found"):
        spectrum = reader.get_spectrum(250, 200, calibrate=True)

    assert not spectrum.calibrated


# ============================================================================
# New tests for calibration file fallback matching strategy
# ============================================================================


def test_exact_match_backward_compatibility():
    """Test Tier 1: exact stem match for backward compatibility."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    data_file = fixtures_dir / "20240215_exact.hdr"

    assert data_file.exists(), f"Test fixture not found: {data_file}"

    # Should find exact match calibration file
    calib_file = find_calibration_file(data_file)

    assert calib_file is not None
    assert calib_file.name == "20240215_exact_calibFrame.hdr"
    assert calib_file.parent == fixtures_dir


def test_date_prefix_fallback_matching():
    """Test Tier 2: date prefix fallback with warning."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    data_file = fixtures_dir / "20240215_prefix.hdr"

    assert data_file.exists(), f"Test fixture not found: {data_file}"

    # Should find date-prefix match and issue warning
    with pytest.warns(UserWarning, match="Calibration file matched by date prefix"):
        calib_file = find_calibration_file(data_file)

    assert calib_file is not None
    assert "2024-02-15" in calib_file.name
    assert "_calibFrame.hdr" in calib_file.name
    assert calib_file.parent == fixtures_dir


def test_multiple_calibration_files_alphabetical():
    """Test that multiple calibration files are ordered alphabetically."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    data_file = fixtures_dir / "20240215_prefix.hdr"

    # Should pick first alphabetically when multiple matches exist
    with pytest.warns(UserWarning):
        calib_file = find_calibration_file(data_file)

    # The file starting with 2024-02-15--07-01-20 should come before 2024-02-15--08-30-15
    expected_name = "2024-02-15--07-01-20_round-0_cam-2_calibFrame.hdr"
    assert calib_file.name == expected_name


def test_fallback_warning_message():
    """Test that warning message contains correct information."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    data_file = fixtures_dir / "20240215_prefix.hdr"

    with pytest.warns(UserWarning) as record:
        find_calibration_file(data_file)

    # Extract warning message
    warning_msg = str(record[0].message)

    # Verify key components in warning
    assert "Calibration file matched by date prefix" in warning_msg
    assert "20240215_prefix_calibFrame.hdr" in warning_msg
    assert "2024-02-15" in warning_msg


def test_no_calibration_file_found():
    """Test graceful return when no calibration file exists."""
    fixtures_dir = Path(__file__).parent / "fixtures"

    # Create temporary data file without calibration match
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        no_match_file = tmp_path / "99991231_no_match.hdr"
        no_match_file.write_text("BYTEORDER I\nLAYOUT BIL\n")

        # Should return None without warning
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            calib_file = find_calibration_file(no_match_file)

        assert calib_file is None
        # No warning should be raised
        assert len(w) == 0


def test_invalid_date_format_graceful_failure():
    """Test that invalid date formats are handled gracefully."""
    fixtures_dir = Path(__file__).parent / "fixtures"

    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # Data file with non-numeric start (invalid date format)
        invalid_file = tmp_path / "ABC12345_data.hdr"
        invalid_file.write_text("BYTEORDER I\nLAYOUT BIL\n")

        # Should return None without warning
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            calib_file = find_calibration_file(invalid_file)

        assert calib_file is None
        assert len(w) == 0


def test_normalize_date_to_iso():
    """Test helper function _normalize_date_to_iso."""
    # Valid conversions
    assert _normalize_date_to_iso("20240215") == "2024-02-15"
    assert _normalize_date_to_iso("20000101") == "2000-01-01"
    assert _normalize_date_to_iso("20991231") == "2099-12-31"

    # Invalid inputs should raise ValueError
    with pytest.raises(ValueError, match="Expected 8-digit date"):
        _normalize_date_to_iso("2024215")  # 7 digits

    with pytest.raises(ValueError, match="Expected 8-digit date"):
        _normalize_date_to_iso("202402150")  # 9 digits

    with pytest.raises(ValueError, match="Expected 8-digit date"):
        _normalize_date_to_iso("2024-02-15")  # Non-numeric

    with pytest.raises(ValueError, match="Expected 8-digit date"):
        _normalize_date_to_iso("202402ab")  # Contains letters


def test_calibrator_from_data_file_exact_match():
    """Test Calibrator.from_data_file with exact match."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    data_file = fixtures_dir / "20240215_exact.hdr"

    calib = Calibrator.from_data_file(data_file)

    assert calib is not None
    assert calib.is_available
    assert "exact_calibFrame" in calib._calib_path.name


def test_calibrator_from_data_file_prefix_match():
    """Test Calibrator.from_data_file with prefix fallback."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    data_file = fixtures_dir / "20240215_prefix.hdr"

    with pytest.warns(UserWarning):
        calib = Calibrator.from_data_file(data_file)

    assert calib is not None
    assert calib.is_available
    assert "2024-02-15" in calib._calib_path.name


def test_calibrator_from_data_file_no_match():
    """Test Calibrator.from_data_file returns None when no match."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        no_match_file = tmp_path / "99991231_no_match.hdr"
        no_match_file.write_text("BYTEORDER I\nLAYOUT BIL\n")

        calib = Calibrator.from_data_file(no_match_file)

        assert calib is None


def test_find_calibration_file_returns_pathlib_path():
    """Test that find_calibration_file returns Path object."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    data_file = fixtures_dir / "20240215_exact.hdr"

    calib_file = find_calibration_file(data_file)

    assert isinstance(calib_file, Path)
    assert calib_file.is_file()
    assert calib_file.suffix == ".hdr"
