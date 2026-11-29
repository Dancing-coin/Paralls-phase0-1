from app.models.gameplay_grant import GrantKind
from app.services.gameplay_grant_pipeline import GameplayGrantPipeline


class QuestRewardHandler:
    def __init__(self, grant_pipeline: GameplayGrantPipeline) -> None:
        self._grant_pipeline = grant_pipeline

    def handle_quest_completed(
        self, quest_id: str, holder_ref: str, world_ts: int
    ) -> list[str]:
        grant_ids = []
        for reward in self._get_quest_rewards(quest_id):
            grant = self._grant_pipeline.grant(
                holder_ref=holder_ref,
                kind=reward["kind"],
                capability_ref=reward["capability_ref"],
                version=reward["version"],
                granted_by=f"quest:{quest_id}",
                granted_at=world_ts,
            )
            grant_ids.append(grant.grant_id)
        return grant_ids

    @staticmethod
    def _get_quest_rewards(quest_id: str) -> list[dict[str, object]]:
        return [
            {
                "kind": GrantKind.ability,
                "capability_ref": "skill:fireball",
                "version": "1.0.0",
            }
        ]
