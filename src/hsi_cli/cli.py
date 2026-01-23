"""CLI interface for hyperspectral image analysis."""

import sys
from pathlib import Path
from typing import Optional
import typer
from rich import print as rprint
from rich.table import Table

from .reader import HSIReader
from .calibration import Calibrator
from .plotter import plot_spectra
from .band_exporter import BandExporter
from .utils import HSIError, CoordinateError

app = typer.Typer(help="Hyperspectral Image Analysis CLI for PSI PlantScreen XY")


@app.command()
def info(
    file: Path = typer.Option(
        ...,
        "--file", "-f",
        help="Path to HDR file",
        exists=True,
        dir_okay=False
    )
):
    """Display hyperspectral image file information."""
    try:
        reader = HSIReader(file)

        # Create info table
        table = Table(title=f"HSI File Info: {file.name}", show_header=True)
        table.add_column("Property", style="cyan", width=20)
        table.add_column("Value", style="green")

        rows, cols, bands = reader.shape
        table.add_row("File", str(file))
        table.add_row("Shape (H×W×B)", f"{rows} × {cols} × {bands}")
        table.add_row("Wavelength Range",
                      f"{reader.wavelengths[0]:.2f} - {reader.wavelengths[-1]:.2f} nm")
        table.add_row("Number of Bands", str(bands))

        # Check for calibration file
        calib = Calibrator.from_data_file(file)
        calib_status = "Available" if calib and calib.is_available else "Not found"
        table.add_row("Calibration File", calib_status)

        # Metadata
        metadata = reader.metadata
        if 'INTEGRATIONTIME' in metadata:
            table.add_row("Integration Time", metadata['INTEGRATIONTIME'])
        if 'GAIN' in metadata:
            table.add_row("Gain", metadata['GAIN'])
        if 'NBITS' in metadata:
            table.add_row("Bit Depth", metadata['NBITS'])

        rprint(table)

    except HSIError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def spectrum(
    file: Path = typer.Option(
        ...,
        "--file", "-f",
        help="Path to HDR file",
        exists=True,
        dir_okay=False
    ),
    x: Optional[int] = typer.Option(
        None,
        "--x",
        help="X coordinate (column)"
    ),
    y: Optional[int] = typer.Option(
        None,
        "--y",
        help="Y coordinate (row)"
    ),
    coords: Optional[Path] = typer.Option(
        None,
        "--coords",
        help="CSV file with x,y coordinates (batch mode)",
        exists=True
    ),
    output: Path = typer.Option(
        "spectrum.png",
        "--output", "-o",
        help="Output file path (PNG, SVG, or PDF)"
    ),
    calibrate: bool = typer.Option(
        False,
        "--calibrate/--no-calibrate",
        help="Apply calibration if available"
    ),
    calib_file: Optional[Path] = typer.Option(
        None,
        "--calib-file",
        help="Manual calibration file path (bypasses auto-detection)",
        exists=True,
        dir_okay=False
    ),
    dpi: int = typer.Option(
        300,
        "--dpi",
        help="Output DPI for PNG format"
    )
):
    """Extract and plot spectral signature from pixel coordinates."""
    try:
        reader = HSIReader(file)

        # Determine coordinates
        coord_list = []

        if coords:
            # Batch mode from CSV
            import csv
            with open(coords, 'r') as f:
                csv_reader = csv.reader(f)
                next(csv_reader, None)  # Skip header if present
                for row in csv_reader:
                    if len(row) >= 2:
                        try:
                            coord_x, coord_y = int(row[0]), int(row[1])
                            coord_list.append((coord_x, coord_y))
                        except ValueError:
                            pass

            if not coord_list:
                rprint("[red]Error:[/red] No valid coordinates found in CSV file")
                raise typer.Exit(1)

        elif x is not None and y is not None:
            # Single pixel mode
            coord_list.append((x, y))

        else:
            rprint("[red]Error:[/red] Must specify either --x/--y or --coords")
            raise typer.Exit(1)

        # Setup calibrator (manual or auto-detect)
        calibrator = None
        if calibrate:
            if calib_file:
                # Manual override
                calibrator = Calibrator(calib_file)
                if not calibrator.is_available:
                    rprint(f"[red]Error:[/red] Manual calibration file not found: {calib_file}")
                    raise typer.Exit(1)
                rprint(f"[cyan]Using manual calibration file: {calib_file.name}[/cyan]")
            else:
                # Auto-detection
                calibrator = Calibrator.from_data_file(reader.hdr_path)
                if calibrator and calibrator.is_available:
                    rprint(f"[cyan]Using auto-detected calibration file: {calibrator._calib_path.name}[/cyan]")

        # Extract spectra
        rprint(f"[cyan]Extracting {len(coord_list)} spectrum/spectra...[/cyan]")
        spectra = []

        for coord_x, coord_y in coord_list:
            try:
                spec = reader.get_spectrum(coord_x, coord_y, calibrate=calibrate, calibrator=calibrator)
                spectra.append(spec)
                rprint(f"  ✓ ({coord_x}, {coord_y}): "
                       f"min={spec.values.min():.2f}, "
                       f"max={spec.values.max():.2f}, "
                       f"mean={spec.values.mean():.2f}")
            except CoordinateError as e:
                rprint(f"  [yellow]⚠ Skipped ({coord_x}, {coord_y}): {e}[/yellow]")

        if not spectra:
            rprint("[red]Error:[/red] No valid spectra extracted")
            raise typer.Exit(1)

        # Plot
        rprint(f"[cyan]Plotting to {output}...[/cyan]")
        plot_spectra(spectra, output, dpi=dpi)

        rprint(f"[green]✓ Saved plot to {output}[/green]")

    except HSIError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def band(
    file: Path = typer.Option(
        ...,
        "--file", "-f",
        help="Path to HDR file",
        exists=True,
        dir_okay=False
    ),
    index: Optional[int] = typer.Option(
        None,
        "--index", "-i",
        help="Band index (0-indexed)"
    ),
    wavelength: Optional[float] = typer.Option(
        None,
        "--wavelength", "-w",
        help="Target wavelength in nm (finds closest match)"
    ),
    output: Path = typer.Option(
        "band.png",
        "--output", "-o",
        help="Output file path (PNG, SVG, or PDF)"
    ),
    calibrate: bool = typer.Option(
        False,
        "--calibrate/--no-calibrate",
        help="Apply calibration if available"
    ),
    calib_file: Optional[Path] = typer.Option(
        None,
        "--calib-file",
        help="Manual calibration file path (bypasses auto-detection)",
        exists=True,
        dir_okay=False
    ),
    grid: bool = typer.Option(
        True,
        "--grid/--no-grid",
        help="Show coordinate grid overlay"
    ),
    grid_spacing: Optional[int] = typer.Option(
        None,
        "--grid-spacing",
        help="Grid line spacing in pixels (auto-detected if not specified)"
    ),
    grid_color: str = typer.Option(
        "auto",
        "--grid-color",
        help="Grid color: auto, cyan, yellow, white, black"
    ),
    grid_alpha: float = typer.Option(
        0.7,
        "--grid-alpha",
        help="Grid transparency (0.0-1.0)",
        min=0.0,
        max=1.0
    ),
    normalize: str = typer.Option(
        "percentile",
        "--normalize",
        help="Normalization method: percentile, minmax, none"
    ),
    colorbar: bool = typer.Option(
        True,
        "--colorbar/--no-colorbar",
        help="Show intensity colorbar"
    ),
    dpi: int = typer.Option(
        150,
        "--dpi",
        help="Output DPI for raster formats"
    )
):
    """Export single spectral band as greyscale image with grid overlay."""
    try:
        # Validate exactly one of index or wavelength specified
        if (index is None) == (wavelength is None):
            rprint("[red]Error:[/red] Must specify exactly one of --index or --wavelength")
            raise typer.Exit(1)

        # Validate normalization method
        if normalize not in ['percentile', 'minmax', 'none']:
            rprint(f"[red]Error:[/red] Invalid normalization method: {normalize}")
            rprint("Valid options: percentile, minmax, none")
            raise typer.Exit(1)

        # Validate grid color
        if grid_color not in ['auto', 'cyan', 'yellow', 'white', 'black']:
            rprint(f"[red]Error:[/red] Invalid grid color: {grid_color}")
            rprint("Valid options: auto, cyan, yellow, white, black")
            raise typer.Exit(1)

        # Load reader
        reader = HSIReader(file)
        rows, cols, bands = reader.shape

        # Setup calibrator (manual or auto-detect)
        calibrator = None
        if calibrate:
            if calib_file:
                # Manual override
                calibrator = Calibrator(calib_file)
                if not calibrator.is_available:
                    rprint(f"[red]Error:[/red] Manual calibration file not found: {calib_file}")
                    raise typer.Exit(1)
                rprint(f"[cyan]Using manual calibration file: {calib_file.name}[/cyan]")
            else:
                # Auto-detection
                calibrator = Calibrator.from_data_file(reader.hdr_path)
                if calibrator and calibrator.is_available:
                    rprint(f"[cyan]Using auto-detected calibration file: {calibrator._calib_path.name}[/cyan]")

        # Extract band
        if index is not None:
            rprint(f"[cyan]Extracting band {index}...[/cyan]")
        else:
            rprint(f"[cyan]Extracting band at wavelength {wavelength}nm...[/cyan]")

        band_data, actual_wavelength, calibrated = reader.get_band(
            band_index=index,
            wavelength=wavelength,
            calibrate=calibrate,
            calibrator=calibrator
        )

        # Display metadata
        actual_index = reader.wavelengths.index(actual_wavelength) if actual_wavelength in reader.wavelengths else -1

        table = Table(title="Band Information", show_header=True)
        table.add_column("Property", style="cyan", width=20)
        table.add_column("Value", style="green")

        table.add_row("Band Index", str(actual_index))
        table.add_row("Wavelength", f"{actual_wavelength:.2f} nm")
        table.add_row("Shape (H×W)", f"{rows} × {cols}")
        table.add_row("Data Range",
                      f"{band_data.min():.2f} - {band_data.max():.2f}")
        table.add_row("Mean Value", f"{band_data.mean():.2f}")
        table.add_row("Calibrated", "Yes" if calibrated else "No")

        rprint(table)

        # Create exporter and export
        rprint(f"[cyan]Exporting to {output}...[/cyan]")

        exporter = BandExporter(
            band_data=band_data,
            wavelength=actual_wavelength,
            band_index=actual_index,
            calibrated=calibrated
        )

        exporter.export(
            output_path=output,
            grid=grid,
            grid_spacing=grid_spacing,
            grid_color=grid_color,
            grid_alpha=grid_alpha,
            normalize=normalize,
            colorbar=colorbar,
            dpi=dpi
        )

        # Success message with grid info
        grid_info = f"grid: {grid_spacing or 'auto'} px, {grid_color}" if grid else "no grid"
        rprint(f"[green]✓ Saved band image to {output} ({grid_info})[/green]")

    except HSIError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except ValueError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
