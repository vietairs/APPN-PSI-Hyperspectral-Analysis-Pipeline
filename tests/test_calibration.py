"""Tests for calibration module."""

import pytest
import numpy as np

from hsi_cli import Calibrator, HSIReader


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
