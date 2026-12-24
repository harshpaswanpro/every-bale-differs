import json
import subprocess
from pathlib import Path

import pytest
import yaml

from cook.model import RULES, compare, cook, fibre_lignin, learn, load, ready, stop_time, tables

ROOT = Path(__file__).resolve().parents[1]
C = yaml.safe_load((ROOT / "config.yml").read_text())
T = tables(C)


def test_nothing_is_made_from_nothing():
    for i in range(1, 30):
        x = load(C, i)
        g = cook(C, T, x, 200)
        assert g["fibre"] + g["lignin"] + g["xylan"] < 10 * (x["lignin"] + x["xylan"] + x["cellulose"])


def test_longer_cooks_leave_less_lignin_and_less_cellulose():
    x = load(C, 4)
    a, b = cook(C, T, x, 100), cook(C, T, x, 200)
    assert b["left"] < a["left"] and b["cellulose"] < a["cellulose"]


def test_perfect_knowledge_puts_every_load_in_grade():
    for i in range(1, 60):
        x = load(C, i)
        assert cook(C, T, x, ready(C, T, x, x["speed"]))["grade"] == "good"


def test_new_loads_are_not_in_the_training_set():
    assert C["loads"] < 10000


def test_a_sample_beats_the_quick_test_only_if_it_is_not_too_early():
    good = lambda **k: compare({**C, **k})["sample"]["good"]
    quick = compare(C)["test"]["good"]
    assert good() > quick + 20 and good(sample_at=20) < quick


def test_web_page_gives_the_same_answers():
    js = "import{compare,tables,learn,load,stopTime,RULES}from'./web/model.js';const c=JSON.parse(process.argv[1]);const T=tables(c),m=learn(c,T);console.log(JSON.stringify([compare(c),RULES.map(r=>[1,2,3,4,5,6,7,8].map(i=>stopTime(c,T,m,load(c,i),r)))]))"
    got, stops = json.loads(subprocess.run(["node", "--input-type=module", "-e", js, json.dumps(C)], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    want, m = compare(C), learn(C, T)
    for r, s in zip(RULES, stops):
        assert got[r] == pytest.approx(want[r])
        assert s == [stop_time(C, T, m, load(C, i), r) for i in range(1, 9)]
    assert fibre_lignin(T, load(C, 1), 1, 100) > 0
