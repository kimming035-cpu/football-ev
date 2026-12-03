#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
football_ev.py
用近5場得失球 + 柏松分佈，計算勝負概率、波膽同 EV。
只需 Python 3 內建庫，執行：python football_ev.py
"""

from __future__ import annotations

import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# =============================================================================
# 輸入（改呢一段，然後執行 python football_ev.py）
# =============================================================================

HOME_NAME = "曼城"
AWAY_NAME = "阿仙奴"

# 近5場總入球 / 總失球
GAMES = 5
HOME_GOALS_FOR = 11
HOME_GOALS_AGAINST = 4
AWAY_GOALS_FOR = 9
AWAY_GOALS_AGAINST = 5

# 勝負盤賠率（主勝 / 和 / 客勝）
ODDS_HOME = 1.85
ODDS_DRAW = 3.80
ODDS_AWAY = 4.20

# 主場優勢（按規則：主隊 +0.25，客隊 -0.10）
HOME_ADV_HOME = 0.25
HOME_ADV_AWAY = -0.10

# 傷停人數
# 主力前鋒傷停：該隊 λ 每人 -0.25
# 主力後衛 / 門將傷停：對手 λ 每人 +0.20
HOME_KEY_FWD_OUT = 0
AWAY_KEY_FWD_OUT = 1  # 例：沙卡傷停
HOME_KEY_DEF_GK_OUT = 0
AWAY_KEY_DEF_GK_OUT = 0

FWD_INJURY_DELTA = -0.25
DEF_GK_INJURY_OPP_DELTA = 0.20

# 柏松入球截斷（0 至 MAX_GOALS，用於加總勝負概率）
MAX_GOALS = 15
MIN_LAMBDA = 0.05

# 要顯示嘅波膽
SCORELINES = (
    (0, 0),
    (1, 0),
    (0, 1),
    (1, 1),
    (2, 1),
    (1, 2),
    (2, 0),
    (0, 2),
)

# =============================================================================
# 計算
# =============================================================================

def poisson_pmf(k: int, lam: float) -> float:
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


def expected_goals() -> tuple[float, float, float, float]:
    """回傳 (基礎λ主, 基礎λ客, 最終λ主, 最終λ客)。"""
    home_gf = HOME_GOALS_FOR / GAMES
    home_ga = HOME_GOALS_AGAINST / GAMES
    away_gf = AWAY_GOALS_FOR / GAMES
    away_ga = AWAY_GOALS_AGAINST / GAMES

    base_home = (home_gf + away_ga) / 2.0
    base_away = (away_gf + home_ga) / 2.0

    lam_home = base_home + HOME_ADV_HOME
    lam_away = base_away + HOME_ADV_AWAY

    # 主力前鋒傷停：扣自己
    lam_home += HOME_KEY_FWD_OUT * FWD_INJURY_DELTA
    lam_away += AWAY_KEY_FWD_OUT * FWD_INJURY_DELTA

    # 主力後衛 / 門將傷停：加對手
    lam_home += AWAY_KEY_DEF_GK_OUT * DEF_GK_INJURY_OPP_DELTA
    lam_away += HOME_KEY_DEF_GK_OUT * DEF_GK_INJURY_OPP_DELTA

    lam_home = max(lam_home, MIN_LAMBDA)
    lam_away = max(lam_away, MIN_LAMBDA)
    return base_home, base_away, lam_home, lam_away


def match_probabilities(lam_home: float, lam_away: float) -> dict:
    score_probs: dict[tuple[int, int], float] = {}
    p_home = p_draw = p_away = 0.0
    for i in range(0, MAX_GOALS + 1):
        for j in range(0, MAX_GOALS + 1):
            p = poisson_pmf(i, lam_home) * poisson_pmf(j, lam_away)
            score_probs[(i, j)] = p
            if i > j:
                p_home += p
            elif i == j:
                p_draw += p
            else:
                p_away += p
    return {
        "score_probs": score_probs,
        "p_home": p_home,
        "p_draw": p_draw,
        "p_away": p_away,
        "mass": p_home + p_draw + p_away,
    }


def ev(prob: float, odds: float) -> float:
    return prob * odds - 1.0


def pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def ev_str(x: float) -> str:
    return f"{x * 100:+.2f}%"


def most_likely_score(score_probs: dict) -> tuple[tuple[int, int], float]:
    return max(score_probs.items(), key=lambda kv: kv[1])


def pick_selection(evs: dict) -> tuple[str, float, bool]:
    """回傳 (首選名稱, EV, 是否正EV可推注)。"""
    best = max(evs, key=evs.get)
    return best, evs[best], evs[best] > 0


def main() -> int:
    if GAMES <= 0:
        print("數據不足：場數必須大於 0。")
        return 1
    if min(ODDS_HOME, ODDS_DRAW, ODDS_AWAY) <= 1:
        print("數據不足：賠率必須大於 1。")
        return 1

    base_home, base_away, lam_home, lam_away = expected_goals()
    result = match_probabilities(lam_home, lam_away)

    p_home = result["p_home"]
    p_draw = result["p_draw"]
    p_away = result["p_away"]
    score_probs = result["score_probs"]

    evs = {
        f"{HOME_NAME}勝": ev(p_home, ODDS_HOME),
        "和": ev(p_draw, ODDS_DRAW),
        f"{AWAY_NAME}勝": ev(p_away, ODDS_AWAY),
    }
    odds_map = {
        f"{HOME_NAME}勝": ODDS_HOME,
        "和": ODDS_DRAW,
        f"{AWAY_NAME}勝": ODDS_AWAY,
    }
    prob_map = {
        f"{HOME_NAME}勝": p_home,
        "和": p_draw,
        f"{AWAY_NAME}勝": p_away,
    }

    (best_i, best_j), best_p = most_likely_score(score_probs)
    pick_name, pick_ev, is_positive = pick_selection(evs)

    print("已計主場 + 傷停")
    print()
    print(f"賽事：{HOME_NAME} vs {AWAY_NAME}（近 {GAMES} 場）")
    print(
        f"基礎 λ：{HOME_NAME} {base_home:.2f}，{AWAY_NAME} {base_away:.2f}"
    )
    print(
        f"調整後 λ：{HOME_NAME} {lam_home:.2f}，{AWAY_NAME} {lam_away:.2f}"
        f"（主場 {HOME_ADV_HOME:+.2f}/{HOME_ADV_AWAY:+.2f}"
        f"，主前鋒傷停 {HOME_KEY_FWD_OUT}、客前鋒傷停 {AWAY_KEY_FWD_OUT}"
        f"，主後衛/門將傷停 {HOME_KEY_DEF_GK_OUT}、客後衛/門將傷停 {AWAY_KEY_DEF_GK_OUT}）"
    )
    print()
    print("波膽機率：")
    for i, j in SCORELINES:
        print(f"  {i}-{j}：{pct(score_probs[(i, j)])}")
    print()
    print("勝負機率同 EV：")
    for name in evs:
        print(
            f"  {name} @ {odds_map[name]:.2f}："
            f"機率 {pct(prob_map[name])}，"
            f"EV {ev_str(evs[name])}"
        )
    print()
    print("----------")
    print(f"唯一首選：{pick_name} @ {odds_map[pick_name]:.2f}")
    print(f"EV：{ev_str(pick_ev)}" + ("" if is_positive else "（非正數，不推注）"))
    print(f"最可能波膽：{best_i}-{best_j}（{pct(best_p)}）")
    if not is_positive:
        print("三個結果 EV 均非正數，只列出最高 EV，不建議下注。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
