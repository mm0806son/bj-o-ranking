"""按"单场比赛积分计算办法"（k=1）为运动员每一场比赛计算得分，输出 CSV。

数据来源：IOF World Ranking 接口
  - 比赛列表：/api/person/{iofid}/results/{ohow}
  - 单场全员成绩：/api/race/{raceId}   （返回若干 group，每组含全部选手成绩）

计分规则见 orienteering_score.py 的文档；本脚本复用其计分逻辑。
冠军 Rmax = 该组全部有效完赛者的原始分 R0 的最大值（即用时最短者）。
"""

from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

from orienteering_score import _round_half_up, MIN_STARTERS

ATHLETE_IOFID = 25530
DATA_DIR = Path("/tmp")          # results_FS.json
RACE_DIR = DATA_DIR / "races"    # {raceId}.json
OUT_CSV = Path("/vol1/1007/projects/ning_zijie_FS_scores.csv")
K = 1.0                          # 题目要求：权重系数固定为 1


def to_seconds(s: str | None) -> float | None:
    """'分:秒' 或 '时:分:秒' -> 秒；非法/占位（如 00:01、空、mp/dsq）返回 None。"""
    if not isinstance(s, str):
        return None
    s = s.strip()
    if not re.fullmatch(r"(\d+:)?\d{1,2}:\d{2}", s):
        return None
    sec = 0
    for part in s.split(":"):
        sec = sec * 60 + int(part)
    # 视 <=1 秒为占位（淘汰赛被淘汰者常标 00:01）
    return float(sec) if sec > 1 else None


def find_athlete_group(race: list[dict]) -> tuple[dict | None, dict | None]:
    """返回 (该运动员所在的组, 该运动员那一行)。"""
    for group in race:
        for row in group.get("results", []):
            if row.get("iofid") == ATHLETE_IOFID:
                return group, row
    return None, None


def compute_row(meta: dict) -> dict:
    """计算单条比赛记录的结果字典。"""
    rid = meta["raceId"]
    race = json.loads((RACE_DIR / f"{rid}.json").read_text())
    group, ath_row = find_athlete_group(race)

    base = {
        "日期": meta["raceDate"][:10],
        "比赛ID": rid,
        "比赛名称": meta["raceName"],
        "项目": meta["raceFormat"],
        "组别": group["group"] if group else "",
        "名次": meta["rank"],
        "用时": meta["result"],
        "用时(秒)": "",
        "有效完赛人数": "",
        "平均用时Mt(秒)": "",
        "冠军原始分Rmax": "",
        "修正方式": "",
        "选手原始分R0": "",
        "选手修正分R": "",
        "最终积分(k=1)": "",
        "官方积分": meta["points"],
        "备注": "",
    }

    if group is None:
        base["备注"] = "运动员未出现在该场任何组别"
        return base

    ath_t = to_seconds(ath_row.get("result"))
    valid_times = [t for t in (to_seconds(r.get("result")) for r in group["results"]) if t]
    base["有效完赛人数"] = len(valid_times)
    base["用时(秒)"] = f"{ath_t:.1f}" if ath_t else ""

    if ath_t is None:
        base["备注"] = "运动员无有效完赛成绩（淘汰/未完赛等）"
        return base
    if len(valid_times) < MIN_STARTERS:
        base["备注"] = f"有效完赛人数 {len(valid_times)} < {MIN_STARTERS}，第九条不计分"
        return base

    # 第一步：Mt 与各人原始分
    mt = round(sum(valid_times) / len(valid_times), 1)
    r0_all = [2000 - 1200 * math.log(t / mt) for t in valid_times]
    r_max = max(r0_all)
    ath_r0 = 2000 - 1200 * math.log(ath_t / mt)

    # 第二步：修正
    if r_max > 3000:
        scale, how = 3000 / r_max, "Rmax>3000 → ×3000/Rmax"
    elif r_max < 2500:
        scale, how = 2500 / r_max, "Rmax<2500 → ×2500/Rmax"
    else:
        scale, how = 1.0, "2500≤Rmax≤3000 → R=R0"
    ath_r = ath_r0 * scale

    # 第三步：最终分
    base.update({
        "平均用时Mt(秒)": f"{mt:.1f}",
        "冠军原始分Rmax": f"{r_max:.2f}",
        "修正方式": how,
        "选手原始分R0": f"{ath_r0:.2f}",
        "选手修正分R": f"{ath_r:.2f}",
        "最终积分(k=1)": _round_half_up(ath_r * K),
    })
    # 官方积分为 0 的有效成绩行 = 淘汰赛资格赛/被取代环节（与同日另一 raceId 重复）
    if meta["points"] == 0:
        base["备注"] = "官方未单独计分（淘汰赛资格赛环节，与同日另一记录重复）"
    return base


def main() -> None:
    meta_list = json.loads((DATA_DIR / "results_FS.json").read_text())
    meta_list.sort(key=lambda m: m["raceDate"], reverse=True)
    rows = [compute_row(m) for m in meta_list]

    fields = list(rows[0].keys())
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"已写出 {len(rows)} 行 -> {OUT_CSV}\n")
    for r in rows:
        print(f"{r['日期']} id={r['比赛ID']:<8} 最终={str(r['最终积分(k=1)']):>5} "
              f"官方={r['官方积分']:>5}  {r['项目'][:13]:13} {r['备注']}")


if __name__ == "__main__":
    main()
