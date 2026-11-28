from typing import Protocol

from app.models.siming_event import FairnessStateSnapshot
from app.models.siming_runtime_state import NarrativeObligationLedgerSnapshot, ProjectionRunSnapshot, StorylineStateSnapshot


class StorylineProjectionRankerPort(Protocol):
    def rerank(self, *, base: ProjectionRunSnapshot, storyline: StorylineStateSnapshot,
               ledger: NarrativeObligationLedgerSnapshot,
               fairness: FairnessStateSnapshot | None = None) -> ProjectionRunSnapshot: ...
