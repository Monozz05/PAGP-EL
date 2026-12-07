# Phase 9 trial accounting by experiment directory

Counts come from progress.json and attempt directories; preserved attempts are never deleted.

| Experiment | Planned | Runner state | Trial states | Attempt dirs | Retried trials | Not started | Inference use |
|---|---|---|---|---|---|---|---|
| p9-final-v1 | 418 | stopped-on-failure | cancelled=1; completed=11 | 12 | none | 406 | excluded (timing instrumentation) |
| p9-final-v2 | 418 | completed | completed=418 | 418 | none | 0 | final |
| p9-timing-pilot-v1 | 9 | completed | completed=9 | 9 | none | 0 | planning only |
