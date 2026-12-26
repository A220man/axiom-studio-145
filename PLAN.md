# Product development plan

Each round completes one feature or repair. Future items are planned, not implemented claims.

## Current round

continue-implementation

## Roadmap

### continue-implementation — Continue implementation and resolve known failures

Status: done

Acceptance:
- Run checks, fix failures, and implement the next planned feature

Implementation: `backend/app/api/memory.py`

Tests: `new test for get_memory_by_key endpoint`

### add-get-memory-by-key — Add get_memory_by_key endpoint

Status: done

Acceptance:
- GET /api/memory/by-key/{key} returns a memory by its key field
- Returns 404 when no memory matches the key

Implementation: `backend/app/api/memory.py`

Tests: `new test for get_memory_by_key endpoint`

