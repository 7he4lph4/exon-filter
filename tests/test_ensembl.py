"""Tests for Ensembl API gene name resolution."""

import pytest

from exon_filter.ensembl import MAX_RETRIES, resolve_gene_names


def test_resolve_known_gene(httpx_mock):
    """Batch resolve returns correct display names."""
    httpx_mock.add_response(
        json={
            "ENSG00000108021": {"display_name": "TASOR2"},
            "ENSG00000134452": {"display_name": "CDC123"},
        },
    )
    result = resolve_gene_names(
        ["ENSG00000108021", "ENSG00000134452"],
        base_url="https://mock.ensembl.org",
    )
    assert result["ENSG00000108021"] == "TASOR2"
    assert result["ENSG00000134452"] == "CDC123"


def test_missing_gene_raises(httpx_mock):
    """Gene ID not in API response raises RuntimeError."""
    httpx_mock.add_response(json={})
    with pytest.raises(RuntimeError, match="could not resolve"):
        resolve_gene_names(
            ["ENSG99999999999"],
            base_url="https://mock.ensembl.org",
        )


def test_api_failure_raises(httpx_mock):
    """All retries exhausted raises RuntimeError."""
    for _ in range(MAX_RETRIES):
        httpx_mock.add_response(status_code=500)
    with pytest.raises(RuntimeError, match="unreachable"):
        resolve_gene_names(
            ["ENSG00000108021"],
            base_url="https://mock.ensembl.org",
        )


def test_client_error_raises(httpx_mock):
    """4xx errors raise immediately without retry."""
    httpx_mock.add_response(status_code=400)
    with pytest.raises(RuntimeError, match="400"):
        resolve_gene_names(
            ["ENSG00000108021"],
            base_url="https://mock.ensembl.org",
        )


def test_empty_input():
    """Empty gene list returns empty dict without API call."""
    assert resolve_gene_names([]) == {}
