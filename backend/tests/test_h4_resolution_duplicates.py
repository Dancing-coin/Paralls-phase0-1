from copy import deepcopy

import pytest

from app.gameplay.fact_type_registry import FactTypeRegistry, RegistrationRejected
from test_credential_fact_type_registry import FACT, declarations


def test_duplicate_resolution_scope_member_is_rejected():
    data = declarations()
    data["resolve_order"]["unrelated"] = [FACT, FACT]

    with pytest.raises(RegistrationRejected, match="facttype_resolution_order_duplicate"):
        FactTypeRegistry.compile(**data)


def test_duplicate_resolution_order_edge_is_rejected():
    data = declarations()
    second = "fact:credential:*:attestation"
    data["facts"][second] = deepcopy(data["facts"][FACT])
    data["resolve_order"] = {
        "before": [[FACT, second], [FACT, second]],
        "unrelated": [],
    }

    with pytest.raises(RegistrationRejected, match="facttype_resolution_order_duplicate"):
        FactTypeRegistry.compile(**data)
from pathlib import Path
import shutil

from app.gameplay.rule_pack_validator import RegistrationRejected as PackRejected, load_pack
from test_rule_pack_validator import HANDLERS, PACK


def test_real_pack_admission_rejects_duplicate_unrelated_fact(tmp_path):
    destination = shutil.copytree(PACK, tmp_path / "duplicate_resolution_pack")
    manifest = destination / "pack.yaml"
    text = manifest.read_text(encoding="utf-8")
    original = '  unrelated: ["fact:credential:*:link"]'
    assert original in text
    manifest.write_text(
        text.replace(original, '  unrelated: ["fact:credential:*:link", "fact:credential:*:link"]'),
        encoding="utf-8",
    )

    with pytest.raises(PackRejected, match="facttype_resolution_order_duplicate"):
        load_pack(destination, handlers=HANDLERS)
