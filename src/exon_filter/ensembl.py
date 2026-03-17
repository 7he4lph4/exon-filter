"""Ensembl REST API client for gene name resolution."""

import logging
import time

import httpx

logger = logging.getLogger(__name__)

ENSEMBL_REST_URL = "https://rest.ensembl.org"
MAX_RETRIES = 3
BACKOFF_BASE = 1  # seconds
BATCH_SIZE = 1000  # Ensembl POST endpoint limit


def resolve_gene_names(
    gene_ids: list[str],
    base_url: str = ENSEMBL_REST_URL,
) -> dict[str, str]:
    """Resolve Ensembl gene IDs to display names via batch POST lookup.

    Chunks into batches of 1000 per Ensembl's POST limit.
    Returns a dict mapping gene_id -> display_name.
    Raises RuntimeError if the API is unreachable or any gene ID cannot be resolved.
    """
    if not gene_ids:
        return {}

    result = {}
    with httpx.Client(timeout=30.0) as client:
        for i in range(0, len(gene_ids), BATCH_SIZE):
            chunk = gene_ids[i : i + BATCH_SIZE]
            result.update(_lookup_batch(client, chunk, base_url))

    logger.info("Resolved %d gene names from Ensembl", len(result))
    return result


def _lookup_batch(
    client: httpx.Client,
    gene_ids: list[str],
    base_url: str,
) -> dict[str, str]:
    """POST a single batch of gene IDs with retry logic."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.post(
                f"{base_url}/lookup/id",
                json={"ids": gene_ids},
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )
            response.raise_for_status()
            data = response.json()

            missing = [gid for gid in gene_ids if gid not in data or "display_name" not in data[gid]]
            if missing:
                raise RuntimeError(f"Ensembl could not resolve gene IDs: {missing}")

            return {gid: data[gid]["display_name"] for gid in gene_ids}

        except httpx.HTTPStatusError as exc:
            if exc.response.status_code < 500:
                raise RuntimeError(
                    f"Ensembl API returned {exc.response.status_code}: {exc}"
                ) from exc
            error = exc

        except httpx.HTTPError as exc:
            error = exc

        if attempt < MAX_RETRIES:
            wait = BACKOFF_BASE * (2 ** (attempt - 1))
            logger.warning("Ensembl API attempt %d/%d failed: %s. Retrying in %ds...", attempt, MAX_RETRIES, error, wait)
            time.sleep(wait)

    raise RuntimeError(f"Ensembl API unreachable after {MAX_RETRIES} attempts")
