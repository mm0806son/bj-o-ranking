"""定向运动 —— 单场比赛积分计算

依据规则（单场比赛运动员积分计算办法）：

第九条  参与积分的赛事组别的出发人数不得低于 12 人。
        （出发人数 < 12 的组别不产生积分。）

第十条  单场比赛运动员积分计算办法

  第一步  计算原始分 R0
        R0 = 2000 - 1200 × ln(t / Mt)
          t  ：选手本场比赛的用时（秒，精确到小数点后一位）
          Mt ：选手所在组别的平均完赛用时（秒，精确到小数点后一位）

  第二步  计算修正分 R
        设该组别冠军（用时最短者）的原始分为 Rmax：
          若 2500 ≤ Rmax ≤ 3000 ：  R = R0
          若        Rmax > 3000 ：  R = R0 / Rmax × 3000
          若        Rmax < 2500 ：  R = R0 / Rmax × 2500

  第三步  计算最终分
        最终单场积分 = round(R × k)        （k 为该比赛权重系数，四舍五入到整数）

说明：
  * 冠军 = 用时最短的选手 = 原始分 R0 最高的选手，故 Rmax 取全组 R0 的最大值。
  * “四舍五入”采用逢五进一（ROUND_HALF_UP），而非 Python 内置 round() 的银行家舍入。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

MIN_STARTERS = 12  # 第九条：出发人数下限


@dataclass
class AthleteScore:
    """单个选手的计分结果。"""

    time_s: float        # 用时 t（秒）
    r0: float            # 原始分 R0
    r: float             # 修正分 R
    final: int           # 最终单场积分（整数）


def _round_half_up(value: float) -> int:
    """四舍五入到整数（逢五进一），避免内置 round 的银行家舍入。"""
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def compute_match_scores(times_s: list[float], k: float) -> list[AthleteScore]:
    """计算某一组别全部选手的单场积分。

    参数：
        times_s : 该组别所有 *完赛* 选手的用时列表（秒），与返回结果一一对应。
        k       : 本场比赛的权重系数。

    返回：
        与 times_s 顺序一致的 AthleteScore 列表。

    异常：
        ValueError : 出发/完赛人数不足 12 人（第九条），或存在非正用时。
    """
    if len(times_s) < MIN_STARTERS:
        raise ValueError(
            f"完赛人数 {len(times_s)} 不足 {MIN_STARTERS} 人，该组别不产生积分（第九条）。"
        )
    if any(t <= 0 for t in times_s):
        raise ValueError("用时必须为正数（秒）。")

    # 用时精确到小数点后一位
    times = [round(t, 1) for t in times_s]

    # Mt：平均完赛用时，精确到小数点后一位
    mt = round(sum(times) / len(times), 1)

    # 第一步：原始分 R0
    r0_list = [2000 - 1200 * math.log(t / mt) for t in times]

    # 第二步：修正分 R —— Rmax 为全组 R0 的最大值（冠军）
    r_max = max(r0_list)
    if r_max > 3000:
        scale = 3000 / r_max
    elif r_max < 2500:
        scale = 2500 / r_max
    else:  # 2500 ≤ Rmax ≤ 3000
        scale = 1.0
    r_list = [r0 * scale for r0 in r0_list]

    # 第三步：最终分 = round(R × k)
    return [
        AthleteScore(time_s=t, r0=r0, r=r, final=_round_half_up(r * k))
        for t, r0, r in zip(times, r0_list, r_list)
    ]


if __name__ == "__main__":
    # 示例：12 名完赛选手用时（秒），本场权重系数 k = 1.0
    demo_times = [
        1850.0, 1920.5, 1988.0, 2005.0, 2070.0, 2110.0,
        2155.0, 2200.0, 2260.0, 2330.0, 2410.0, 2530.0,
    ]
    k = 1.0

    results = compute_match_scores(demo_times, k)
    mt = round(sum(round(t, 1) for t in demo_times) / len(demo_times), 1)

    print(f"完赛人数 = {len(demo_times)}，平均完赛用时 Mt = {mt} 秒，权重 k = {k}\n")
    print(f"{'用时(s)':>9} | {'R0':>8} | {'R':>8} | {'最终分':>6}")
    print("-" * 40)
    for a in results:
        print(f"{a.time_s:>9.1f} | {a.r0:>8.2f} | {a.r:>8.2f} | {a.final:>6d}")
