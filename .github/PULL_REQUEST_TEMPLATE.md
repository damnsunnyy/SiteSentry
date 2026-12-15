## Summary

What audit or crawler behaviour changes?

## Verification

- [ ] `python -m pytest -q`
- [ ] `python -m compileall -q src`
- [ ] No live external target required for tests
- [ ] No credentials, private data, or report exports committed

## Network safety

Confirm that URL validation, robots handling, same-host boundaries, timeouts, and response limits remain intact.
