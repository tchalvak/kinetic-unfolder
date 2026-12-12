import json
import pytest
from scripture_providers import reference_parts, local_read

def test_discontinuous():
    assert reference_parts("Isaiah 61:1-4, 8-11") == ("Isaiah", "61", [1,2,3,4,8,9,10,11])

def test_local(tmp_path):
    (tmp_path / "CEB.json").write_text(json.dumps({"attribution":"Test only","books":{"Isaiah":{"61":{"1":"one","8":"eight"}}}}))
    assert local_read("Isaiah 61:1,8", "CEB", tmp_path) == ("one\neight","Test only")
    with pytest.raises(ValueError):
        local_read("Isaiah 61:2", "CEB", tmp_path)
