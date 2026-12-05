# odds_move.py - 睇賠率升跌：真跌定假跌
# 用法: python odds_move.py --old 2.10 --new 1.85 --minutes 30 --volume-up

import argparse

def classify_move(old, new, minutes, volume_up):
    drop = round(old - new, 3)
    pct = round((old - new) / old * 100, 2) if old else 0
    speed = round(drop / minutes, 4) if minutes > 0 else 0

    if drop >= 0.20 and minutes <= 5 and not volume_up:
        verdict = "假跌 / 誘盤 - 跌得太急，量冇跟，唔好追"
        risk = "高"
    elif drop >= 0.10 and minutes <= 60 and volume_up:
        verdict = "真跌 - 有錢真係入緊，方向可信"
        risk = "低"
    elif drop <= -0.10 and volume_up:
        verdict = "真升 / 睇淡 - 資金走緊，避開"
        risk = "中"
    elif 0 < drop < 0.10:
        verdict = "輕微跌 - 未夠證據，睇多陣"
        risk = "中"
    elif drop == 0:
        verdict = "冇郁 - 冇訊號"
        risk = "低"
    else:
        verdict = "假升 / 唔明朗 - 唔好亂跟"
        risk = "中"

    return {"old": old, "new": new, "drop": drop, "pct": pct,
            "minutes": minutes, "speed_per_min": speed,
            "volume_up": volume_up, "verdict": verdict, "risk": risk}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--old", type=float, required=True)
    p.add_argument("--new", type=float, required=True)
    p.add_argument("--minutes", type=float, default=30)
    p.add_argument("--volume-up", action="store_true")
    a = p.parse_args()
    r = classify_move(a.old, a.new, a.minutes, a.volume_up)
    print(f"舊: {r['old']} -> 新: {r['new']}")
    print(f"跌幅: {r['drop']} ({r['pct']}%) / {r['minutes']}分鐘 / 每分鐘 {r['speed_per_min']}")
    print(f"成交量有升: {r['volume_up']}")
    print(f"判斷: {r['verdict']} | 風險: {r['risk']}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
