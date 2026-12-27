"""1982년 이후 기록을 만드는 스크립트가 함께 쓰는 것들."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work/history"
RAW = WORK / "raw"
KAGGLE = RAW / "kbo-player-stats-19822025.zip"

# 구단의 계보. 이름이 바뀐 구단을 이을 때 쓴다. 해체 뒤 새로 창단한 구단(현대와 우리, 쌍방울과 SK)은 잇지 않는다.
LINE = {"MBC": "LG", "OB": "두산", "해태": "KIA", "빙그레": "한화", "SK": "SSG", "삼미": "현대", "청보": "현대", "태평양": "현대", "우리": "키움", "히어로즈": "키움", "넥센": "키움"}


def line(team: str) -> str:
    return LINE.get(team, team)


def outs(ip: object) -> int:
    """'128 2/3', '1\\/3', '197' 같은 이닝을 아웃 수로 바꾼다."""
    return sum(int(x.split("/")[0]) if "/" in x else 3 * int(float(x)) for x in str(ip).replace("\\", "").split())


def base() -> tuple[pd.DataFrame, pd.DataFrame]:
    """시즌 자료(공식 기록을 모은 Kaggle 자료). 타자와 투수."""
    import zipfile
    z = zipfile.ZipFile(KAGGLE)
    name = {k: next(n for n in z.namelist() if k in n) for k in ("batting", "pitching")}
    b, p = (pd.read_csv(z.open(name[k]), dtype={"Id": str}).rename(columns={"Id": "id", "Season": "season", "Player": "name", "Team": "team", "TBF": "BF"}) for k in ("batting", "pitching"))
    p["outs"] = p.IP.map(outs)
    assert not b.duplicated(["season", "id"]).any() and not p.duplicated(["season", "id"]).any()
    return b, p


sys.dont_write_bytecode = True
