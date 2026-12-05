# football_full.py - 8條規則完整版
# 用法例子:
# python football_full.py --odds 1.99 --home-avg 1.80 --away-avg 1.10 --home-matches 5 --away-matches 5 --open 2.10 --volume-up --home --confirm-lineup
# 傷停: --miss-fw 1 --miss-mf 1 --miss-df 0
# 場地: --altitude --bad-weather --long-travel

import argparse, math

def poisson(k, lam):
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--odds", type=float, required=True, help="即時盤歐盤, 例 1.99")
    p.add_argument("--open", type=float, default=None, help="初盤歐盤")
    p.add_argument("--home-avg", type=float, required=True)
    p.add_argument("--away-avg", type=float, required=True)
    p.add_argument("--home-matches", type=int, default=5)
    p.add_argument("--away-matches", type=int, default=5)
    p.add_argument("--miss-fw", type=int, default=0)
    p.add_argument("--miss-mf", type=int, default=0)
    p.add_argument("--miss-df", type=int, default=0)
    p.add_argument("--home", action="store_true", help="主隊係我哋揀嗰隊")
    p.add_argument("--altitude", action="store_true")
    p.add_argument("--bad-weather", action="store_true")
    p.add_argument("--long-travel", action="store_true")
    p.add_argument("--volume-up", action="store_true")
    p.add_argument("--minutes", type=float, default=30, help="賠率移動用咗幾多分鐘")
    p.add_argument("--confirm-lineup", action="store_true", help="有確認陣容先計")
    p.add_argument("--bankroll", type=float, default=1000)
    a = p.parse_args()

    # 規則 4: 數據足夠?
    data_ok = a.home_matches >= 5 and a.away_matches >= 5
    data_status = "足夠" if data_ok else "不足"
    lineup_status = "已確認" if a.confirm_lineup else "未確認，唔計入"

    # 規則 5: 場地調整, 總封頂 +-0.20
    adj = 0.0
    adj_notes = []
    if a.altitude:
        adj -= 0.08; adj_notes.append("高原 -0.08")
    if a.bad_weather:
        adj -= 0.03; adj_notes.append("惡劣天氣 -0.03")
    if a.long_travel:
        adj -= 0.05; adj_notes.append("遠征 -0.05")
    if a.home:
        # 正常主場已包在賠率, 唔重複計
        adj_notes.append("正常主場: 已包在賠率，唔重複計")
    adj = max(-0.20, min(0.20, adj))

    # 規則 7: 傷停扣 lambda
    lam_home = a.home_avg
    lam_away = a.away_avg
    lam_home -= a.miss_fw * 0.25 + a.miss_mf * 0.15
    lam_away += a.miss_df * 0.15
    lam_home = max(0.05, lam_home)
    lam_away = max(0.05, lam_away)
    # 場地調整入 lambda (主隊 lambda)
    lam_home = max(0.05, lam_home + adj)

    # 規則 3: Bivariate Poisson 簡化版 - 獨立 + 輕微相關修正, 截 0..15
    # 計主勝 / 和 / 客勝 + 波膽
    scores = []
    p_home = p_draw = p_away = 0.0
    for h in range(16):
        for aw in range(16):
            # 相關修正: 和波輕微加權, 避免低估和局
            corr = 1.0
            if h == aw:
                corr = 1.08
            prob = poisson(h, lam_home) * poisson(aw, lam_away) * corr
            scores.append((prob, h, aw))
            if h > aw: p_home += prob
            elif h == aw: p_draw += prob
            else: p_away += prob
    total = p_home + p_draw + p_away
    p_home, p_draw, p_away = p_home/total, p_draw/total, p_away/total
    scores.sort(reverse=True)
    top3 = scores[:3]

    # 我哋揀主勝做首選例子: 用主勝率計 EV, 如要揀客勝可改 odds 對應
    # 規則 2: EV = (勝率 x 賠率) - 1, 馬會 0.99 = 歐盤 1.99, 用即時盤
    prob_pick = p_home
    ev = (prob_pick * a.odds) - 1
    # 信心率 = 勝率
    confidence = prob_pick * 100

    # 規則 8: 賠率移動
    move_note = "冇初盤對比"
    fake = False
    if a.open is not None:
        diff = a.open - a.odds
        if diff > 0.10:
            if a.volume_up:
                move_note = f"初盤 {a.open} -> 即時 {a.odds}, 跌 {diff:.2f}, 有量跟 = 真跌"
            else:
                move_note = f"初盤 {a.open} -> 即時 {a.odds}, 跌 {diff:.2f}, 冇量跟 + 冇消息 = 假跌 / 誘盤"
                fake = True
        elif diff < -0.10:
            move_note = f"初盤 {a.open} -> 即時 {a.odds}, 升 {-diff:.2f}, 資金走緊"
        else:
            move_note = f"初盤 {a.open} -> 即時 {a.odds}, 變動細 (<0.10), 冇明顯訊號"

    # 注碼: Kelly 1/4, 封頂 2% 本金, EV<=0 或假跌 = 0
    kelly = max(0, (prob_pick * a.odds - 1) / (a.odds - 1)) if a.odds > 1 else 0
    stake_pct = min(kelly * 0.25, 0.02)
    if ev <= 0 or fake or not data_ok:
        stake_pct = 0
    stake = round(a.bankroll * stake_pct, 2)

    # 規則 6: 只俾一個首選, 唔 Skip
    print("=== 完整分析 ===")
    print(f"數據: {data_status} (主 {a.home_matches}場 / 客 {a.away_matches}場)")
    print(f"陣容: {lineup_status}")
    print(f"調整後入球期望: 主 {lam_home:.2f} / 客 {lam_away:.2f} | 場地調整 {adj:+.2f} (封頂 ±0.20) | {', '.join(adj_notes) if adj_notes else '無'}")
    print(f"傷停: 前鋒缺 {a.miss_fw} (-0.25/人) 中場缺 {a.miss_mf} (-0.15/人) 後衛缺 {a.miss_df} (對手 +0.15/人)")
    print(f"Poisson: 主勝 {p_home*100:.1f}% / 和 {p_draw*100:.1f}% / 客勝 {p_away*100:.1f}%")
    print("頭3波膽:")
    for prob, h, aw in top3:
        print(f"  {h}-{aw}: {prob/total*100:.1f}%")
    print(f"賠率移動: {move_note} | EV 用即時盤 {a.odds}")
    print(f"EV = ({prob_pick:.3f} x {a.odds}) - 1 = {ev:+.3f}")
    print("--- 首選 (只一個) ---")
    print(f"首選: 主勝 | 賠率 {a.odds} | EV {ev:+.3f} | 信心率 {confidence:.1f}% | 注碼 ${stake} ({stake_pct*100:.1f}% 本金)")
    if ev <= 0:
        print("建議: EV <= 0, 唔買")
    if fake:
        print("警告: 假跌，唔好追")
    if not data_ok:
        print("警告: 數據不足，注碼歸 0")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
