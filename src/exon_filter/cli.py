"""CLI entry point for exon skip event filtering."""

import json
import logging
import sys
from pathlib import Path

import typer

from exon_filter import __version__
from exon_filter.ensembl import ENSEMBL_REST_URL, resolve_gene_names
from exon_filter.filter import filter_events, load_events

app = typer.Typer(add_completion=False)
logger = logging.getLogger(__name__)


def version_callback(value: bool) -> None:
    if value:
        print(f"exon-filter {__version__}")
        raise typer.Exit()


@app.command()
def main(
    events_file: Path = typer.Argument(..., help="Path to SplAdder events TSV file", exists=True),
    output: Path = typer.Option("filtered_events.json", "--output", "-o", help="Output JSON path"),
    ensembl_url: str = typer.Option(ENSEMBL_REST_URL, "--ensembl-url", help="Ensembl REST API base URL"),
    version: bool = typer.Option(False, "--version", "-v", callback=version_callback, is_eager=True, help="Show version"),
) -> None:
    """Filter exon skip events and enrich with gene names."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
        stream=sys.stderr,
    )

    df = load_events(events_file)
    logger.info("Loaded %d events from %s", len(df), events_file)

    df = filter_events(df)
    logger.info("Filtered to %d events", len(df))

    gene_ids = df["gene_name"].unique().to_list()
    gene_map = resolve_gene_names(gene_ids, base_url=ensembl_url)

    # Rename gene_name (Ensembl IDs) to gene_id, add resolved display names
    df = df.rename({"gene_name": "gene_id"})
    df = df.with_columns(
        df["gene_id"].replace_strict(gene_map).alias("gene_name")
    )
    records = df.to_dicts()
    output.write_text(json.dumps(records, indent=2))
    logger.info("Wrote %d events to %s", len(records), output)
