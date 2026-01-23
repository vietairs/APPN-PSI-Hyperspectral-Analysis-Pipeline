#!/usr/bin/env python3
"""Create minimal test HDR and BIL files for calibration tests."""

from pathlib import Path
import struct
import sys

def create_minimal_hdr_file(hdr_path: Path, nbands: int = 480):
    """Create minimal valid HDR file for testing."""
    content = f"""BYTEORDER I
LAYOUT BIL
NROWS 10
NCOLS 10
NBANDS {nbands}
NBITS 12
WAVELENGTHS
"""
    # Add minimal wavelength data
    wavelengths = [349.50 + i * 1.125 for i in range(nbands)]
    content += "\n".join(str(w) for w in wavelengths)
    content += "\nWAVELENGTHS_END\n"

    hdr_path.write_text(content)


def create_minimal_bil_file(bil_path: Path, nbands: int = 480):
    """Create minimal valid BIL file for testing."""
    # BIL format: 10 rows, 10 cols, 480 bands
    # Each value is 12-bit (stored in uint16)
    rows, cols = 10, 10
    total_values = rows * cols * nbands

    # Create dummy data with small values (12-bit range: 0-4095)
    data = bytes([0] * (total_values * 2))  # 2 bytes per uint16
    bil_path.write_bytes(data)


def main():
    fixtures_dir = Path(__file__).parent

    # Create test files for exact match test
    create_minimal_hdr_file(fixtures_dir / "20240215_exact.hdr")
    create_minimal_bil_file(fixtures_dir / "20240215_exact.bil")
    create_minimal_hdr_file(fixtures_dir / "20240215_exact_calibFrame.hdr")
    create_minimal_bil_file(fixtures_dir / "20240215_exact_calibFrame.bil")

    # Create test files for prefix match test
    create_minimal_hdr_file(fixtures_dir / "20240215_prefix.hdr")
    create_minimal_bil_file(fixtures_dir / "20240215_prefix.bil")
    create_minimal_hdr_file(fixtures_dir / "2024-02-15--07-01-20_round-0_cam-2_calibFrame.hdr")
    create_minimal_bil_file(fixtures_dir / "2024-02-15--07-01-20_round-0_cam-2_calibFrame.bil")

    # Secondary match for alphabetical ordering test
    create_minimal_hdr_file(fixtures_dir / "2024-02-15--08-30-15_round-1_cam-1_calibFrame.hdr")
    create_minimal_bil_file(fixtures_dir / "2024-02-15--08-30-15_round-1_cam-1_calibFrame.bil")

    print(f"Created test fixture files in {fixtures_dir}")

    # List created files
    for hdr_file in sorted(fixtures_dir.glob("*.hdr")):
        print(f"  - {hdr_file.name}")


if __name__ == "__main__":
    main()
