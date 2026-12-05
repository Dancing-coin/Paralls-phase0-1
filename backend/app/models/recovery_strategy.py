from enum import Enum


class RecoveryStrategy(str, Enum):
    """司命数据层恢复策略。"""

    replay = "replay"
    snapshot = "snapshot"
    catch_up = "catch_up"
