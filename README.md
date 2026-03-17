# Exon Skip Event Filter

Filters SplAdder exon skip events by junction confidence and PSI, fetches gene names from Ensembl, and outputs JSON. Designed as a CLI tool for use in orchestrated pipelines.

## Usage

```bash
# Local
pip install .
exon-filter events.txt -o filtered_events.json

# Docker
docker build -t exon-filter .
docker run -v $(pwd):/data exon-filter /data/events.txt -o /data/filtered_events.json
```

A pre-generated `filtered_events.json` is included for inspection.

## Filtering Criteria

1. Keep all `exon_skip*` events per spec
2. All `*_conf` values >= 10
3. PSI between 0.1 and 0.9

## Tests

```bash
pip install ".[dev]"
pytest
```

## Assumptions

- `exon_skip*` prefix per spec includes entries like `exon_skip_dummy_gain` and `exon_skip_gain_dummy`. If only canonical events are desired, the filter can be tightened to `exon_skip.`
- `nan` PSI values are treated as missing and excluded
- Gene names are resolved via Ensembl's batch POST endpoint instead of individual GET lookups to minimize API calls
- Ensembl API failures and unresolvable gene IDs both raise RuntimeError to prevent bad data from entering the pipeline
- `gene_name` column (Ensembl IDs) is renamed to `gene_id`, and a new `gene_name` column is added with the human-readable name
