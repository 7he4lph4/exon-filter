"""Tests for exon skip event filtering logic."""

from pathlib import Path

import polars as pl
import pytest

from exon_filter.filter import filter_events, load_events

EVENTS_FILE = Path(__file__).parent.parent / "events.txt"


DEFAULT_CONF = {"sample:e1e2_conf": 20, "sample:e2e3_conf": 20, "sample:e1e3_conf": 20}


def _make_df(rows: list[dict]) -> pl.DataFrame:
    """Build a minimal test DataFrame with only filter-relevant columns."""
    records = [{**DEFAULT_CONF, "sample:psi": 0.5, **r} for r in rows]
    return pl.DataFrame(records)


class TestEventIdFilter:
    def test_keeps_canonical_exon_skip(self):
        df = _make_df([{"event_id": "exon_skip.1"}])
        assert len(filter_events(df)) == 1

    def test_excludes_intron_retention(self):
        df = _make_df([{"event_id": "intron_retention.1"}])
        assert len(filter_events(df)) == 0

    def test_keeps_dummy_entries_per_spec(self):
        """Dummy/gain entries match exon_skip* glob and are kept per spec."""
        df = _make_df([
            {"event_id": "exon_skip_dummy_gain.1"},
            {"event_id": "exon_skip_gain_dummy.1"},
        ])
        assert len(filter_events(df)) == 2


class TestConfFilter:
    def test_excludes_low_conf(self):
        df = _make_df([{"event_id": "exon_skip.1", "sample:e1e2_conf": 9}])
        assert len(filter_events(df)) == 0

    def test_keeps_boundary_conf(self):
        df = _make_df([
            {"event_id": "exon_skip.1", "sample:e1e2_conf": 10, "sample:e2e3_conf": 10, "sample:e1e3_conf": 10},
        ])
        assert len(filter_events(df)) == 1

    def test_any_single_low_conf_excludes(self):
        df = _make_df([{"event_id": "exon_skip.1", "sample:e1e3_conf": 5}])
        assert len(filter_events(df)) == 0


class TestPsiFilter:
    def test_excludes_low_psi(self):
        df = _make_df([{"event_id": "exon_skip.1", "sample:psi": 0.05}])
        assert len(filter_events(df)) == 0

    def test_excludes_high_psi(self):
        df = _make_df([{"event_id": "exon_skip.1", "sample:psi": 0.95}])
        assert len(filter_events(df)) == 0

    def test_excludes_null_psi(self):
        df = _make_df([{"event_id": "exon_skip.1", "sample:psi": None}])
        assert len(filter_events(df)) == 0

    def test_keeps_boundary_psi(self):
        df = _make_df([
            {"event_id": "exon_skip.1", "sample:psi": 0.1},
            {"event_id": "exon_skip.2", "sample:psi": 0.9},
        ])
        assert len(filter_events(df)) == 2


class TestInputValidation:
    def test_missing_conf_columns_raises(self):
        df = pl.DataFrame({"event_id": ["exon_skip.1"], "sample:psi": [0.5]})
        with pytest.raises(ValueError, match="No confidence columns"):
            filter_events(df)

    def test_missing_psi_column_raises(self):
        df = pl.DataFrame({"event_id": ["exon_skip.1"], "sample:e1e2_conf": [20]})
        with pytest.raises(ValueError, match="No PSI column"):
            filter_events(df)


class TestRealData:
    def test_events_file_exists(self):
        assert EVENTS_FILE.exists()

    def test_load_events(self):
        df = load_events(EVENTS_FILE)
        assert len(df) > 0

    def test_all_outputs_are_exon_skips(self):
        df = load_events(EVENTS_FILE)
        filtered = filter_events(df)
        assert all(eid.startswith("exon_skip") for eid in filtered["event_id"].to_list())

    def test_no_intron_retention_in_output(self):
        df = load_events(EVENTS_FILE)
        filtered = filter_events(df)
        assert not any(eid.startswith("intron_retention") for eid in filtered["event_id"].to_list())
