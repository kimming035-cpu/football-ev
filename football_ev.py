# -*- coding: utf-8 -*-
"""
football_ev.py
近5場 + 柏松，計勝負概率、波膽同 EV。
執行：python football_ev.py
自測：python football_ev.py --test-rule9
"""
from __future__ import annotations
import math
import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

HOME_NAME = "曼城"
AWAY_NAME = "阿仙奴"
GAMES = 5
HOME_GOALS_FOR = 11
HOME_GOALS_AGAINST = 4
AWAY_GOALS_FOR = 9
AWAY_GOALS_AGAINST = 5
ODDS_HOME = 1.85
ODDS_DRAW = 3.80
ODDS_AWAY = 4.20
HOME_ADV_HOME = 0.25
HOME_ADV_AWAY = -0.10
AH_LINE = -1.0
ODDS_AH_HOME = 1.89
ODDS_AH_AWAY = 1.83
OU_LINE = 3.5
ODDS_OVER = 2.75
ODDS_UNDER = 1.38
RULE9_DIRECTION = ""  # 留空=自動揀最高正EV
HOME_KEY_FWD_OUT = 0
AWAY_KEY_FWD_OUT = 1
HOME_KEY_DEF_GK_OUT = 0
AWAY_KEY_DEF_GK_OUT = 0
FWD_INJURY_DELTA = -0.25
DEF_GK_INJURY_OPP_DELTA = 0.20
MAX_GOALS = 15
MIN_LAMBDA = 0.05
SCORELINES = ((0,0),(1,0),(0,1),(1,1),(2,1),(1,2),(2,0),(0,2))

def poisson_pmf(k: int, lam: float) -> float:
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

def expected_goals():
    home_gf = HOME_GOALS_FOR / GAMES
    home_ga = HOME_GOALS_AGAINST / GAMES
    away_gf = AWAY_GOALS_FOR / GAMES
    away_ga = AWAY_GOALS_AGAINST / GAMES
    base_home = (home_gf + away_ga) / 2.0
    base_away = (away_gf + home_ga) / 2.0
    lam_home = base_home + HOME_ADV_HOME
    lam_away = base_away + HOME_ADV_AWAY
    lam_home += HOME_KEY_FWD_OUT * FWD_INJURY_DELTA
    lam_away += AWAY_KEY_FWD_OUT * FWD_INJURY_DELTA
    lam_home += AWAY_KEY_DEF_GK_OUT * DEF_GK_INJURY_OPP_DELTA
    lam_away += HOME_KEY_DEF_GK_OUT * DEF_GK_INJURY_OPP_DELTA
    return base_home, base_away, max(lam_home, MIN_LAMBDA), max(lam_away, MIN_LAMBDA)

def match_probabilities(lam_home: float, lam_away: float):
    score_probs = {}
    p_home = p_draw = p_away = 0.0
    for i in range(MAX_GOALS + 1):
        for j in range(MAX_GOALS + 1):
            p = poisson_pmf(i, lam_home) * poisson_pmf(j, lam_away)
            score_probs[(i, j)] = p
            if i > j: p_home += p
            elif i == j: p_draw += p
            else: p_away += p
    return score_probs, p_home, p_draw, p_away

def ev(prob: float, odds: float) -> float:
    return prob * odds - 1.0
def pct(x: float) -> str:
    return f"{x * 100:.2f}%"
def ev_str(x: float) -> str:
    return f"{x * 100:+.2f}%"
def most_likely_score(score_probs: dict):
    return max(score_probs.items(), key=lambda kv: kv[1])

# ---------- Rule 9 + 亞洲盤 ----------
def _fmt_rule9_num(x: float) -> str:
    s = f"{float(x):.3f}".rstrip("0").rstrip(".")
    if "." not in s: s += ".0"
    return s

def check_rule_9(direction, ev_pct, lam_home, lam_away) -> str:
    """合格回傳成句訊息，唔合格回傳 FAIL。"""
    allowed = {"上盤", "下盤", "平手", "大", "細"}
    if direction not in allowed: return "FAIL"
    if ev_pct is None or lam_home is None or lam_away is None: return "FAIL"
    return f"今次揀{direction}，係因為 EV = {float(ev_pct):.2f}%，入主 = {_fmt_rule9_num(lam_home)}，入客 = {_fmt_rule9_num(lam_away)}"

def _quarter_split(line: float):
    frac = abs(line) % 1.0
    sign = 1.0 if line >= 0 else -1.0
    mag = abs(line)
    if abs(frac - 0.25) < 1e-9 or abs(frac - 0.75) < 1e-9:
        return [sign * (mag - 0.25), sign * (mag + 0.25)]
    return [line]

def _single_line_outcome(diff: float, line: float) -> str:
    result = diff + line
    frac = abs(line) % 1.0
    if abs(frac - 0.5) < 1e-9:
        return "win" if result > 0 else "lose"
    if result > 0: return "win"
    if result == 0: return "push"
    return "lose"

def asian_ev(score_probs, line_for_side: float, odds: float, side: str) -> float:
    parts = _quarter_split(line_for_side)
    part_evs = []
    for pline in parts:
        p_win = p_push = p_lose = 0.0
        for (i, j), p in score_probs.items():
            diff = (i - j) if side == "home" else (j - i)
            o = _single_line_outcome(diff, pline)
            if o == "win": p_win += p
            elif o == "push": p_push += p
            else: p_lose += p
        part_evs.append(p_win * odds + p_push * 1.0 - 1.0)
    return sum(part_evs) / len(part_evs)

def pick_rule9_direction(markets: dict, lam_home: float, lam_away: float, manual: str = ""):
    """回傳 (direction, pick_ev, market, status)
    status: ok / all_negative / fail
    自動模式一定有方向，唔會因為方向空而 fail。
    """
    if not markets:
        return None, None, None, "fail"
    if manual and manual in markets:
        return manual, markets[manual]["ev"], markets[manual], "ok"
    # 揀最高 EV
    direction = max(markets, key=lambda d: markets[d]["ev"])
    pick_ev = markets[direction]["ev"]
    market = markets[direction]
    if pick_ev < 0 and all(m["ev"] < 0 for m in markets.values()):
        return direction, pick_ev, market, "all_negative"
    return direction, pick_ev, market, "ok"

def _selftest_rule9_argentina() -> None:
    """阿根廷女足 vs 烏拉圭女足 Rule 9 測試（唔改 Rules 1-8 計法）"""
    expected = "今次揀大，係因為 EV = 76.15%，入主 = 1.4，入客 = 3.0"
    got = check_rule_9("大", 76.15, 1.4, 3.0)
    assert got == expected, f"Rule9 測試失敗：{got}"
    assert check_rule_9("大", None, 1.4, 3.0) == "FAIL"
    assert check_rule_9("大", 76.15, None, 3.0) == "FAIL"
    assert check_rule_9("大", 76.15, 1.4, None) == "FAIL"
    assert check_rule_9("錯方向", 76.15, 1.4, 3.0) == "FAIL"
    print(got)
    print("Rule 9 自測通過（阿根廷女足 vs 烏拉圭女足）")

# ---------- 主程式 ----------
def main() -> int:
    base_home, base_away, lam_home, lam_away = expected_goals()
    score_probs, p_home, p_draw, p_away = match_probabilities(lam_home, lam_away)
    p_over = sum(p for (i, j), p in score_probs.items() if i + j > OU_LINE)
    p_under = sum(p for (i, j), p in score_probs.items() if i + j < OU_LINE)

    markets = {
        "上盤": {"label": f"主 {AH_LINE:+.1f}", "odds": ODDS_AH_HOME, "ev": asian_ev(score_probs, AH_LINE, ODDS_AH_HOME, "home")},
        "下盤": {"label": f"客 {-AH_LINE:+.1f}", "odds": ODDS_AH_AWAY, "ev": asian_ev(score_probs, -AH_LINE, ODDS_AH_AWAY, "away")},
        "平手": {"label": "和", "odds": ODDS_DRAW, "ev": ev(p_draw, ODDS_DRAW)},
        "大": {"label": f"大 {OU_LINE}", "odds": ODDS_OVER, "ev": ev(p_over, ODDS_OVER)},
        "細": {"label": f"細 {OU_LINE}", "odds": ODDS_UNDER, "ev": ev(p_under, ODDS_UNDER)},
    }

    print(f"{HOME_NAME} vs {AWAY_NAME} | 入主 = {_fmt_rule9_num(lam_home)}，入客 = {_fmt_rule9_num(lam_away)}")
    print(f"基礎入主 {base_home:.2f} 基礎入客 {base_away:.2f} | P主 {pct(p_home)} P和 {pct(p_draw)} P客 {pct(p_away)}")
    print()
    print("讓球／大細 EV (Rule 9 用)：")
    for d in ("上盤", "下盤", "平手", "大", "細"):
        if d not in markets: continue
        m = markets[d]
        print(f"  {d} {m['label']} @ {m['odds']} EV：{ev_str(m['ev'])}")
    print()
    print("------------")

    direction, pick_ev, market, status = pick_rule9_direction(markets, lam_home, lam_away, RULE9_DIRECTION.strip())

    if status == "fail" or direction is None:
        print("Rule 9 FAIL：缺 EV／入主／入客，或方向錯誤")
        return 2

    if status == "all_negative":
        print("全部 EV 負數，唔建議下注")
        print(f"最高係 {direction} {market['label']} EV：{ev_str(pick_ev)}")
        (best_i, best_j), best_p = most_likely_score(score_probs)
        print(f"最可能波膽：{best_i}-{best_j} ({pct(best_p)})")
        return 0

    rule9_msg = check_rule_9(direction, pick_ev * 100.0, lam_home, lam_away)
    if rule9_msg == "FAIL":
        print("Rule 9 FAIL：缺 EV／入主／入客，或方向錯誤")
        return 2

    print(f"唯一首選：{direction} {market['label']}")
    print(rule9_msg)
    print(f"EV：{ev_str(pick_ev)}")
    (best_i, best_j), best_p = most_likely_score(score_probs)
    print(f"最可能波膽：{best_i}-{best_j} ({pct(best_p)})")
    return 0

if __name__ == "__main__":
    import sys as _sys
    if len(_sys.argv) > 1 and _sys.argv[1] == "--test-rule9":
        _selftest_rule9_argentina()
        raise SystemExit(0)
    raise SystemExit(main())
