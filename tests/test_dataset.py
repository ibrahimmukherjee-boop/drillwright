from drillwright.dataset import new_record, to_sft_messages
from drillwright.packs_loader import list_packs, load_pack


def test_packs_load():
    packs = list_packs()
    assert len(packs) >= 8
    pack = load_pack("appsec_vuln_loc")
    assert "system_prompt" in pack


def test_sft_export():
    rec = new_record("dfir", "triage", {"signals": "x"}, {"priority": "high"})
    pack = load_pack("dfir")
    msg = to_sft_messages(rec, pack["system_prompt"])
    assert msg["messages"][0]["role"] == "system"
    assert msg["messages"][-1]["role"] == "assistant"
