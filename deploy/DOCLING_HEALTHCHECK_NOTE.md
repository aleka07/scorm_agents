# Docling Serve Healthcheck Issue

> **Date:** 2026-03-20
> **Status:** Workaround active (cron restart every 60 min)

## Problem

The `docling-serve` Docker image has a **broken healthcheck** baked into it:

```python
python -c "import os, time; start=os.path.getmtime('/proc/1/cmdline'); exit(0 if (time.time()-start)<1800 else 1)"
```

It marks the container **unhealthy after 30 minutes of uptime** regardless of actual service health. This causes Docker to report `(unhealthy)` status even when Docling is working fine.

Additionally, long PDF conversions (e.g. `2512.24601v1.pdf`) can hang indefinitely — polling forever without completing.

## Current Workaround

A **cron job** restarts the container every hour:

```
0 * * * * docker restart docling-serve
```

Installed in the service user crontab. Check with: `crontab -l`

## Proper Fix (TODO)

Override the healthcheck in `docker-compose.yml` with a real probe:

```yaml
services:
  docling-serve:
    # ...existing config...
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5001/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

This eliminates the fake 30-minute timer and removes the need for the cron restart.

## To Remove the Cron Workaround

```bash
# Option 1: Remove ALL cron jobs (quick, if docling is your only cron job)
crontab -r

# Option 2: Remove just the docling line (if you have other cron jobs)
crontab -e
# → delete the line: 0 * * * * docker restart docling-serve
# → save and exit

# Verify it's gone
crontab -l
```



## Drop ChromaDB and summaries
```bash
rm -rf data/chroma data/summaries data/chunks
```
