"""Utility functions and exceptions for HSI operations."""

from pathlib import Path


class HSIError(Exception):
    """Base exception for HSI operations."""
    pass


class FileNotFoundError(HSIError):
    """Raised when required file is missing."""
    pass


class CoordinateError(HSIError):
    """Raised when coordinates are out of bounds."""
    pass


def validate_hdr_path(path: Path) -> Path:
    """
    Ensure HDR file exists and has correct extension.

    Args:
        path: Path to HDR file

    Returns:
        Validated Path object

    Raises:
        FileNotFoundError: If file doesn't exist
        HSIError: If file doesn't have .hdr extension
    """
    if not path.exists():
        raise FileNotFoundError(f"HDR file not found: {path}")
    if path.suffix.lower() != '.hdr':
        raise HSIError(f"Expected .hdr file, got: {path.suffix}")
    return path


def get_bil_path(hdr_path: Path) -> Path:
    """
    Derive BIL path from HDR path.

    Args:
        hdr_path: Path to HDR file

    Returns:
        Path to corresponding BIL file

    Raises:
        FileNotFoundError: If BIL file doesn't exist
    """
    bil_path = hdr_path.with_suffix('.bil')
    if not bil_path.exists():
        raise FileNotFoundError(f"BIL file not found: {bil_path}")
    return bil_path


def find_calibration_file(hdr_path: Path) -> Path | None:
    """
    Find calibration frame file for given HDR file.

    PSI calibration files follow naming pattern: {stem}_calibFrame.hdr

    Args:
        hdr_path: Path to data HDR file

    Returns:
        Path to calibration HDR file if found, None otherwise
    """
    stem = hdr_path.stem
    calib_name = f"{stem}_calibFrame.hdr"
    calib_path = hdr_path.parent / calib_name

    if calib_path.exists():
        return calib_path
    return None
