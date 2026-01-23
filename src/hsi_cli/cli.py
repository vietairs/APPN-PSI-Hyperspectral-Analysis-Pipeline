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

        # Extract spectra
        rprint(f"[cyan]Extracting {len(coord_list)} spectrum/spectra...[/cyan]")
        spectra = []

        for coord_x, coord_y in coord_list:
            try:
                spec = reader.get_spectrum(coord_x, coord_y, calibrate=calibrate)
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


if __name__ == "__main__":
    app()
