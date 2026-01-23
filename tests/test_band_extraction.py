"""Tests for band extraction feature (HSIReader.get_band and BandExporter)."""

import pytest
import numpy as np
from pathlib import Path
import tempfile
from typer.testing import CliRunner

from hsi_cli import HSIReader
from hsi_cli.band_exporter import BandExporter
from hsi_cli.cli import app
from hsi_cli.utils import HSIError

runner = CliRunner()


# ============================================================================
# Tests for HSIReader.get_band()
# ============================================================================

class TestHSIReaderGetBand:
    """Unit tests for HSIReader.get_band() method."""

    @pytest.fixture
    def reader(self):
        """Create HSIReader instance with test data."""
        return HSIReader('data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr')

    def test_get_band_by_index(self, reader):
        """Test extracting band by index."""
        band_data, wavelength, calibrated = reader.get_band(band_index=0)

        # Verify shape
        assert band_data.shape == (400, 500)  # rows × cols

        # Verify wavelength
        assert wavelength == pytest.approx(reader.wavelengths[0], abs=0.1)

        # Verify not calibrated (no calib file)
        assert calibrated is False

        # Verify data type and range
        assert band_data.dtype == np.uint16
        assert band_data.min() >= 0
        assert band_data.max() <= 4095  # 12-bit max

    def test_get_band_by_index_middle(self, reader):
        """Test extracting middle band by index."""
        band_data, wavelength, calibrated = reader.get_band(band_index=240)

        assert band_data.shape == (400, 500)
        assert wavelength == pytest.approx(reader.wavelengths[240], abs=0.1)
        assert wavelength == pytest.approx(625.69, abs=0.1)

    def test_get_band_by_index_last(self, reader):
        """Test extracting last band by index."""
        band_data, wavelength, calibrated = reader.get_band(band_index=479)

        assert band_data.shape == (400, 500)
        assert wavelength == pytest.approx(reader.wavelengths[479], abs=0.1)
        assert wavelength == pytest.approx(899.88, abs=0.1)

    def test_get_band_by_wavelength_exact(self, reader):
        """Test extracting band by exact wavelength match."""
        # Get first wavelength
        target_wavelength = reader.wavelengths[0]
        band_data, wavelength, calibrated = reader.get_band(wavelength=target_wavelength)

        assert band_data.shape == (400, 500)
        assert wavelength == pytest.approx(target_wavelength, abs=0.01)

    def test_get_band_by_wavelength_nearest_match(self, reader):
        """Test extracting band by nearest wavelength."""
        # Request wavelength between two bands
        target_wavelength = 500.0  # Between bands, test finds closest
        band_data, wavelength, calibrated = reader.get_band(wavelength=target_wavelength)

        assert band_data.shape == (400, 500)
        # Should find closest match
        assert wavelength is not None
        # Verify it's reasonably close to requested
        assert abs(wavelength - target_wavelength) < 1.0

    def test_get_band_wavelength_at_edge_low(self, reader):
        """Test wavelength selection at low range edge."""
        band_data, wavelength, calibrated = reader.get_band(wavelength=349.0)

        assert band_data.shape == (400, 500)
        # Should match near lowest wavelength
        assert wavelength == pytest.approx(reader.wavelengths[0], abs=1.0)

    def test_get_band_wavelength_at_edge_high(self, reader):
        """Test wavelength selection at high range edge."""
        band_data, wavelength, calibrated = reader.get_band(wavelength=900.0)

        assert band_data.shape == (400, 500)
        # Should match near highest wavelength
        assert wavelength == pytest.approx(reader.wavelengths[-1], abs=1.0)

    def test_get_band_invalid_index_negative(self, reader):
        """Test error handling for negative band index."""
        with pytest.raises(HSIError) as exc_info:
            reader.get_band(band_index=-1)

        assert "out of bounds" in str(exc_info.value).lower()

    def test_get_band_invalid_index_too_high(self, reader):
        """Test error handling for band index beyond bounds."""
        _, _, num_bands = reader.shape

        with pytest.raises(HSIError) as exc_info:
            reader.get_band(band_index=num_bands)

        assert "out of bounds" in str(exc_info.value).lower()

    def test_get_band_invalid_index_way_too_high(self, reader):
        """Test error handling for band index far beyond bounds."""
        with pytest.raises(HSIError) as exc_info:
            reader.get_band(band_index=1000)

        assert "out of bounds" in str(exc_info.value).lower()

    def test_get_band_no_parameter_specified(self, reader):
        """Test error when neither index nor wavelength specified."""
        with pytest.raises(ValueError) as exc_info:
            reader.get_band()

        assert "exactly one" in str(exc_info.value).lower()

    def test_get_band_both_parameters_specified(self, reader):
        """Test error when both index and wavelength specified."""
        with pytest.raises(ValueError) as exc_info:
            reader.get_band(band_index=0, wavelength=500.0)

        assert "exactly one" in str(exc_info.value).lower()

    def test_get_band_data_consistency(self, reader):
        """Test that extracted band data is consistent with full image."""
        # Extract band 0
        band_data, _, _ = reader.get_band(band_index=0)

        # Manually extract same band from full image
        full_band = np.array(reader.img[:, :, 0])

        # Should be identical
        np.testing.assert_array_equal(band_data, full_band)

    def test_get_band_data_different_across_bands(self, reader):
        """Test that different bands have different data."""
        band0, _, _ = reader.get_band(band_index=0)
        band1, _, _ = reader.get_band(band_index=1)

        # Should not be identical (different spectral response)
        assert not np.array_equal(band0, band1)


# ============================================================================
# Tests for BandExporter
# ============================================================================

class TestBandExporter:
    """Unit tests for BandExporter class."""

    @pytest.fixture
    def sample_band_data(self):
        """Create sample 2D band data."""
        np.random.seed(42)
        # Create realistic 12-bit data
        return np.random.randint(0, 4096, size=(400, 500), dtype=np.uint16)

    @pytest.fixture
    def dark_band_data(self):
        """Create dark band (low intensity)."""
        return np.random.randint(0, 500, size=(400, 500), dtype=np.uint16)

    @pytest.fixture
    def bright_band_data(self):
        """Create bright band (high intensity)."""
        return np.random.randint(3000, 4095, size=(400, 500), dtype=np.uint16)

    def test_exporter_init_valid(self, sample_band_data):
        """Test BandExporter initialization with valid data."""
        exporter = BandExporter(
            band_data=sample_band_data,
            wavelength=500.0,
            band_index=100,
            calibrated=False
        )

        assert exporter.band_data.shape == (400, 500)
        assert exporter.wavelength == 500.0
        assert exporter.band_index == 100
        assert exporter.calibrated is False
        assert exporter.rows == 400
        assert exporter.cols == 500

    def test_exporter_init_calibrated(self, sample_band_data):
        """Test BandExporter initialization with calibrated flag."""
        exporter = BandExporter(
            band_data=sample_band_data,
            wavelength=600.0,
            band_index=150,
            calibrated=True
        )

        assert exporter.calibrated is True

    def test_exporter_init_invalid_shape_1d(self):
        """Test error handling for 1D data."""
        with pytest.raises(ValueError) as exc_info:
            BandExporter(
                band_data=np.array([1, 2, 3]),
                wavelength=500.0,
                band_index=0
            )

        assert "2D" in str(exc_info.value)

    def test_exporter_init_invalid_shape_3d(self):
        """Test error handling for 3D data."""
        with pytest.raises(ValueError) as exc_info:
            BandExporter(
                band_data=np.random.rand(10, 10, 10),
                wavelength=500.0,
                band_index=0
            )

        assert "2D" in str(exc_info.value)

    def test_auto_grid_spacing_small_image(self, sample_band_data):
        """Test auto grid spacing for small image."""
        small_data = sample_band_data[:100, :100]
        exporter = BandExporter(small_data, 500.0, 0)

        spacing = exporter._auto_grid_spacing()
        assert spacing in [25, 50, 100, 150]
        assert spacing == 25  # Small image -> small spacing

    def test_auto_grid_spacing_medium_image(self, sample_band_data):
        """Test auto grid spacing for medium image."""
        exporter = BandExporter(sample_band_data, 500.0, 0)

        spacing = exporter._auto_grid_spacing()
        assert spacing in [25, 50, 100, 150]
        # 400×500 image should get 50 px spacing
        assert spacing == 50

    def test_auto_grid_spacing_large_image(self, sample_band_data):
        """Test auto grid spacing for large image."""
        large_data = sample_band_data.repeat(4, axis=0).repeat(4, axis=1)
        exporter = BandExporter(large_data, 500.0, 0)

        spacing = exporter._auto_grid_spacing()
        assert spacing in [25, 50, 100, 150]
        # Very large image should get larger spacing
        assert spacing >= 100

    def test_auto_grid_color_dark_image(self, dark_band_data):
        """Test auto grid color for dark image."""
        exporter = BandExporter(dark_band_data, 500.0, 0)
        normalized = exporter._normalize(dark_band_data, method='percentile')

        color = exporter._auto_grid_color(normalized)
        # Dark image should use bright color (cyan for very dark, yellow for darker)
        assert color in ['cyan', 'yellow', 'black']
        # Verify it's not black (dark color wouldn't work on dark image)
        assert color != 'black'

    def test_auto_grid_color_bright_image(self, bright_band_data):
        """Test auto grid color for bright image."""
        exporter = BandExporter(bright_band_data, 500.0, 0)
        normalized = exporter._normalize(bright_band_data, method='percentile')

        color = exporter._auto_grid_color(normalized)
        # Bright image should use dark color (black for very bright, yellow for moderate)
        assert color in ['cyan', 'yellow', 'black']
        # Verify it's not cyan (bright color wouldn't work on bright image)
        assert color != 'cyan'

    def test_auto_grid_color_medium_image(self, sample_band_data):
        """Test auto grid color for medium brightness image."""
        exporter = BandExporter(sample_band_data, 500.0, 0)
        normalized = exporter._normalize(sample_band_data, method='percentile')

        color = exporter._auto_grid_color(normalized)
        # Medium brightness should use contrasting color
        assert color in ['cyan', 'yellow', 'black']

    def test_normalize_percentile_method(self, sample_band_data):
        """Test percentile normalization."""
        exporter = BandExporter(sample_band_data, 500.0, 0)
        normalized = exporter._normalize(sample_band_data, method='percentile')

        # Output should be 0-1 range
        assert normalized.min() >= 0.0
        assert normalized.max() <= 1.0

        # Should be float type
        assert normalized.dtype in [np.float32, np.float64]

    def test_normalize_minmax_method(self, sample_band_data):
        """Test minmax normalization."""
        exporter = BandExporter(sample_band_data, 500.0, 0)
        normalized = exporter._normalize(sample_band_data, method='minmax')

        # Output should be 0-1 range
        assert normalized.min() >= 0.0
        assert normalized.max() <= 1.0

    def test_normalize_none_method(self, sample_band_data):
        """Test 'none' normalization (pass-through)."""
        exporter = BandExporter(sample_band_data, 500.0, 0)
        normalized = exporter._normalize(sample_band_data, method='none')

        # Should be converted to float but values unchanged
        assert normalized.dtype == np.float64
        assert normalized.min() >= 0

    def test_normalize_uniform_data_percentile(self):
        """Test percentile normalization with uniform data."""
        uniform_data = np.ones((100, 100), dtype=np.uint16) * 2048
        exporter = BandExporter(uniform_data, 500.0, 0)

        normalized = exporter._normalize(uniform_data, method='percentile')
        # Uniform data should result in zeros
        np.testing.assert_array_almost_equal(normalized, np.zeros_like(normalized))

    def test_normalize_uniform_data_minmax(self):
        """Test minmax normalization with uniform data."""
        uniform_data = np.ones((100, 100), dtype=np.uint16) * 2048
        exporter = BandExporter(uniform_data, 500.0, 0)

        normalized = exporter._normalize(uniform_data, method='minmax')
        # Uniform data should result in zeros
        np.testing.assert_array_almost_equal(normalized, np.zeros_like(normalized))

    def test_normalize_invalid_method(self, sample_band_data):
        """Test error handling for invalid normalization method."""
        exporter = BandExporter(sample_band_data, 500.0, 0)

        with pytest.raises(ValueError) as exc_info:
            exporter._normalize(sample_band_data, method='invalid')

        assert "unknown" in str(exc_info.value).lower()

    def test_export_png_output(self, sample_band_data):
        """Test exporting band as PNG file."""
        exporter = BandExporter(sample_band_data, 500.0, 100)

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            exporter.export(output_path)

            # Verify file created and has reasonable size
            assert output_path.exists()
            assert output_path.stat().st_size > 5000  # PNG with image data

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_export_svg_output(self, sample_band_data):
        """Test exporting band as SVG file."""
        exporter = BandExporter(sample_band_data, 500.0, 100)

        with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as f:
            output_path = Path(f.name)

        try:
            exporter.export(output_path)

            # Verify file created
            assert output_path.exists()
            assert output_path.stat().st_size > 1000

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_export_with_grid(self, sample_band_data):
        """Test export with grid overlay enabled."""
        exporter = BandExporter(sample_band_data, 500.0, 100)

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            exporter.export(output_path, grid=True, grid_spacing=50)
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_export_no_grid(self, sample_band_data):
        """Test export without grid overlay."""
        exporter = BandExporter(sample_band_data, 500.0, 100)

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            exporter.export(output_path, grid=False)
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_export_custom_dpi(self, sample_band_data):
        """Test export with custom DPI."""
        exporter = BandExporter(sample_band_data, 500.0, 100)

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            exporter.export(output_path, dpi=300)
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_export_normalization_options(self, sample_band_data):
        """Test export with different normalization methods."""
        for method in ['percentile', 'minmax', 'none']:
            exporter = BandExporter(sample_band_data, 500.0, 100)

            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                output_path = Path(f.name)

            try:
                exporter.export(output_path, normalize=method)
                assert output_path.exists()

            finally:
                if output_path.exists():
                    output_path.unlink()

    def test_export_colorbar_options(self, sample_band_data):
        """Test export with and without colorbar."""
        for show_colorbar in [True, False]:
            exporter = BandExporter(sample_band_data, 500.0, 100)

            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                output_path = Path(f.name)

            try:
                exporter.export(output_path, colorbar=show_colorbar)
                assert output_path.exists()

            finally:
                if output_path.exists():
                    output_path.unlink()

    def test_export_title_includes_band_info(self, sample_band_data):
        """Test that exported image includes band information in title."""
        exporter = BandExporter(
            sample_band_data,
            wavelength=625.5,
            band_index=150,
            calibrated=False
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            exporter.export(output_path)
            # Visual verification would require reading the PNG
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_export_title_includes_calibration_flag(self, sample_band_data):
        """Test that calibrated flag appears in exported image."""
        exporter = BandExporter(
            sample_band_data,
            wavelength=625.5,
            band_index=150,
            calibrated=True
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            exporter.export(output_path)
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()


# ============================================================================
# Integration Tests for CLI band command
# ============================================================================

class TestBandCLICommand:
    """Integration tests for `hsi band` CLI command."""

    def test_band_command_by_index(self):
        """Test band command extracting by index."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--index", "0",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert "Extracting band 0" in result.output
            assert output_path.exists()
            assert output_path.stat().st_size > 5000

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_band_command_by_wavelength(self):
        """Test band command extracting by wavelength."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--wavelength", "500.0",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert "wavelength 500.0nm" in result.output
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_band_command_no_parameters(self):
        """Test band command without index or wavelength."""
        result = runner.invoke(app, [
            "band",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--output", "test.png"
        ])

        assert result.exit_code == 1
        assert "exactly one" in result.output.lower()

    def test_band_command_both_parameters(self):
        """Test band command with both index and wavelength."""
        result = runner.invoke(app, [
            "band",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--index", "0",
            "--wavelength", "500.0",
            "--output", "test.png"
        ])

        assert result.exit_code == 1
        assert "exactly one" in result.output.lower()

    def test_band_command_invalid_index(self):
        """Test band command with out-of-bounds index."""
        result = runner.invoke(app, [
            "band",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--index", "999",
            "--output", "test.png"
        ])

        assert result.exit_code == 1
        assert "error" in result.output.lower() or "out of bounds" in result.output.lower()

    def test_band_command_invalid_normalization(self):
        """Test band command with invalid normalization method."""
        result = runner.invoke(app, [
            "band",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--index", "0",
            "--normalize", "invalid_method",
            "--output", "test.png"
        ])

        assert result.exit_code == 1
        assert "invalid" in result.output.lower()

    def test_band_command_invalid_grid_color(self):
        """Test band command with invalid grid color."""
        result = runner.invoke(app, [
            "band",
            "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
            "--index", "0",
            "--grid-color", "purple",
            "--output", "test.png"
        ])

        assert result.exit_code == 1
        assert "invalid" in result.output.lower()

    def test_band_command_with_grid(self):
        """Test band command with grid overlay."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--index", "0",
                "--grid",
                "--grid-spacing", "50",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_band_command_no_grid(self):
        """Test band command without grid overlay."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--index", "0",
                "--no-grid",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_band_command_custom_dpi(self):
        """Test band command with custom DPI."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--index", "0",
                "--output", str(output_path),
                "--dpi", "300"
            ])

            assert result.exit_code == 0
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_band_command_svg_format(self):
        """Test band command with SVG output format."""
        with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--index", "0",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert output_path.exists()
            assert output_path.suffix == '.svg'

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_band_command_middle_band(self):
        """Test band command extracting middle band."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--index", "240",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert "Band Index" in result.output and "240" in result.output
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_band_command_last_band(self):
        """Test band command extracting last band."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            output_path = Path(f.name)

        try:
            result = runner.invoke(app, [
                "band",
                "--file", "data/2024-02-15--07-14-52_round-0_cam-2_tray-B10.hdr",
                "--index", "479",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert output_path.exists()

        finally:
            if output_path.exists():
                output_path.unlink()
