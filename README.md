# bj-o-ranking

北京市定向运动员排名积分计算工具。从 IOF World Ranking 抓取 WRE 成绩，按单场比赛积分办法计算每位选手的得分。

## 文件

- `orienteering_score.py` —— 计分规则与可复用的计分函数 `compute_match_scores(times, k)`。
- `generate_scores.py` —— 从 IOF 接口抓取某选手的全部成绩，逐场算分并导出 CSV。

## 计分办法（单场）

```
R0 = 2000 - 1200 × ln(t / Mt)          # t: 用时(秒); Mt: 该组平均完赛用时(秒)
R  = R0                                 # 2500 ≤ Rmax ≤ 3000
   = R0 / Rmax × 3000                   # Rmax > 3000
   = R0 / Rmax × 2500                   # Rmax < 2500
最终积分 = round(R × k)                  # k: 比赛权重系数
```

- Rmax 为该组冠军（用时最短者）的原始分。
- 出发人数 < 12 的组别不计分。

## 用法

```bash
python3 generate_scores.py    # 生成 CSV
```

修改 `generate_scores.py` 顶部的 `ATHLETE_IOFID` 可切换运动员，`K` 为权重系数。

数据接口：`/api/person/{iofid}/results/{ohow}`（成绩列表）、`/api/race/{raceId}`（单场全员成绩）。
