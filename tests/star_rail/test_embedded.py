import json

from bs4 import BeautifulSoup

from prydwen.parsing.embedded import collection, inline_records


def test_length_prefixed_text_does_not_hide_or_spoof_following_json():
    opaque = '\u00e9\n8:{"characters":[{"slug":"fake","name":"Fake"}]}'
    payload = {"characters": [{"slug": "real", "name": "Real"}]}
    stream = f':HL["/page.css","style"]\n2:T{len(opaque.encode()):x},{opaque}3:' + json.dumps(payload) + "\n"
    scripts = "".join(
        f"<script>self.__next_f.push({json.dumps([1, stream[offset : offset + 7]])})</script>"
        for offset in range(0, len(stream), 7)
    )
    result = inline_records(BeautifulSoup(scripts, "lxml"))
    assert collection(result, "characters", {"slug", "name"}) == payload["characters"]


def test_truncated_length_prefixed_text_is_not_reinterpreted_as_json():
    stream = '2:Tffff,\n3:{"characters":[{"slug":"fake","name":"Fake"}]}\n'
    scripts = f"<script>self.__next_f.push({json.dumps([1, stream])})</script>"
    assert inline_records(BeautifulSoup(scripts, "lxml")) == []
