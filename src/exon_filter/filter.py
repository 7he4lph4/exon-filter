"""Pure filtering logic for exon skip events."""

from pathlib import Path

import polars as pl


def load_events(path: Path) -> pl.DataFrame:
    """Load a SplAdder events TSV file."""
    return pl.read_csv(path, separator="\t", null_values=["nan"])


def filter_events(df: pl.DataFrame) -> pl.DataFrame:
    """Filter to keep only relevant exon skip events.

    Criteria:
        1. event_id starts with "exon_skip"
        2. All *_conf values >= 10
        3. psi between 0.1 and 0.9
    """
    # Keep exon_skip* events per spec
    df = df.filter(pl.col("event_id").str.starts_with("exon_skip"))

    # All confidence columns must be >= 10
    conf_cols = [c for c in df.columns if c.endswith("_conf")]
    if not conf_cols:
        raise ValueError("No confidence columns (*_conf) found in input data")
    df = df.filter(pl.all_horizontal(*[pl.col(c) >= 10 for c in conf_cols]))

    # PSI between 0.1 and 0.9
    psi_col = next((c for c in df.columns if c.endswith("psi")), None)
    if psi_col is None:
        raise ValueError("No PSI column (*psi) found in input data")
    df = df.filter(
        pl.col(psi_col).is_not_null()
        & (pl.col(psi_col) >= 0.1)
        & (pl.col(psi_col) <= 0.9)
    )

    return df
