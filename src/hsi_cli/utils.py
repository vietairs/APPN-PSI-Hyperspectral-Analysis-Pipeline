"""Utility functions and exceptions for HSI operations."""

import warnings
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


def _normalize_date_to_iso(date_compact: str) -> str:
    """
    Convert compact date format (YYYYMMDD) to ISO format (YYYY-MM-DD).

    Args:
        date_compact: 8-digit date string (e.g., "20240215")

    Returns:
        ISO formatted date string (e.g., "2024-02-15")

    Raises:
        ValueError: If input is not exactly 8 digits

    Examples:
        >>> _normalize_date_to_iso("20240215")
        "2024-02-15"
    """
    if len(date_compact) != 8 or not date_compact.isdigit():
        raise ValueError(
            f"Expected 8-digit date (YYYYMMDD), got: {date_compact}"
        )

    year = date_compact[:4]
    month = date_compact[4:6]
    day = date_compact[6:8]

    return f"{year}-{month}-{day}"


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
    Find calibration frame file using fallback strategy.

    Strategy:
    1. Exact stem match: {stem}_calibFrame.hdr
    2. Date prefix match: {YYYY-MM-DD}*_calibFrame.hdr (converted from YYYYMMDD)
    3. Return None if no match

    Args:
        hdr_path: Path to data HDR file

    Returns:
        Path to calibration HDR file if found, None otherwise

    Examples:
        Data: "20240215_sample.hdr"
        Tier 1: "20240215_sample_calibFrame.hdr" (exact match)
        Tier 2: "2024-02-15--07-01-20_round-0_cam-2_calibFrame.hdr" (date prefix)
    """
    stem = hdr_path.stem
    parent = hdr_path.parent

    # Tier 1: Exact stem match (backward compatible)
    exact_match = parent / f"{stem}_calibFrame.hdr"
    if exact_match.exists():
        return exact_match

    # Tier 2: Date prefix match with format conversion
    # Extract date from filename (assumes YYYYMMDD at start)
    if len(stem) >= 8 and stem[:8].isdigit():
        date_compact = stem[:8]  # e.g., "20240215"
        date_iso = _normalize_date_to_iso(date_compact)  # e.g., "2024-02-15"

        # Find all calibration files with matching date prefix
        pattern = f"{date_iso}*_calibFrame.hdr"
        matches = sorted(parent.glob(pattern))

        if matches:
            selected = matches[0]  # Alphabetically first
            warnings.warn(
                f"Calibration file matched by date prefix: {selected.name}\n"
                f"  Expected exact match: {stem}_calibFrame.hdr\n"
                f"  Found {len(matches)} file(s) with date {date_iso}, using first alphabetically.",
                UserWarning,
                stacklevel=2
            )
            return selected

    # Tier 3: No match found
    return None
