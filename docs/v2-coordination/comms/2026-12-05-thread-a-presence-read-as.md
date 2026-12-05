# A Presence historical read slice

A is completing the approved M2-2 historical Presence reader in `read_as.py`, `place_passability_runtime.py`, `m6_5_siege_runtime.py` and the Place tests. Existing cross-domain authorization covers the Presence input and reader work. The slice reuses registered Owner, FactType and EventSchema declarations.

Focused regression returned 145 passed with 5 warnings. Real production-builder tests exposed and fixed its Information-only registry, which excluded both Presence and Morale. Evidence is `docs/verification/m2-2-presence-read-as-20261205.md`. Selection and broader verification are being recorded there. Presence session-envelope routing follows as a separate unit.
