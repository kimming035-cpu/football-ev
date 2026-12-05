import math

def poisson(k, lam):
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

def f(t):
    return float(input(t))

print("=== V4_fix：亞洲盤 quarter 盤 EV 已更正 ===")
hs = f("主隊近10場場均入球：")
hc = f("主隊近10場場均失球：")
aws = f("客隊近10場場均入球：")
awc = f("客隊近10場場均失球：")
h2h = f("對賽調整 (例 0 / 0.10 / -0.10)：")
home_split = f("主隊主場加成：")
away_split = f("客隊作客加成：")
w_home = f("天氣對主隊 (晴0 雨-0.10 大風-0.15)：")
w_away = f("天氣對客隊：")
line_home = f("主隊陣容對主隊入球：")
line_away = f("客隊陣容對客隊入球：")
def_home = f("主隊後衛傷停，令客隊加多少：")
def_away = f("客隊後衛傷停，令主隊加多少：")
mot_home = f("主隊戰意：")
mot_away = f("客隊戰意：")
home_adv = f("主場優勢 (一般0.15)：")

lam_home = max(0.05, ((hs + awc)/2) + home_adv + h2h + home_split + w_home + line_home + def_away + mot_home)
lam_away = max(0.05, ((aws + hc)/2) + h2h + away_split + w_away + line_away + def_home + mot_away)
print(f"\nλ：主 {lam_home:.2f} 客 {lam_away:.2f} 總 {lam_home+lam_away:.2f}")

scores = {}
for h in range(11):
    for a in range(11):
        scores[(h,a)] = poisson(h, lam_home) * poisson(a, lam_away)

# --- 更正核心：quarter 盤 = 兩個子盤平均賠付，唔係 贏x賠率+走水x1 ---
def payout_single(diff, line):
    # diff > line 贏，= 走水，< 輸。回報：贏=odds， 走水=1， 輸=0
    # 由呼叫者傳入 odds，呢度只返 0/1/2 狀態
    if diff > line: return 2  # 贏
    if diff == line: return 1  # 走水
    return 0  # 輸

def exp_return_handicap(line, odds, is_home):
    # is_home True = 買主隊嗰邊，False = 買客隊嗰邊
    total_ret = 0.0
    for (h,a), p in scores.items():
        # 主隊讓球差
        diff_home = h - a
        # 拆 quarter：例 -0.25 = 一半 0，一半 -0.5
        if abs(line * 100 % 100) == 25 or abs(line * 100 % 100) == 75:
            if line > 0:
                subs = [math.floor(line), math.floor(line) + 0.5]
            elif line < 0:
                subs = [math.ceil(line), math.ceil(line) - 0.5]
            else:
                subs = [line]
            ret = 0.0
            for sub in subs:
                s = payout_single(diff_home, sub)
                # 主隊視角
                if is_home:
                    ret += (odds if s == 2 else 1.0 if s == 1 else 0.0) / 2
                else:
                    # 客隊視角：主贏盤 = 客輸盤，主走水 = 客走水
                    ret += (0.0 if s == 2 else 1.0 if s == 1 else odds) / 2
            total_ret += p * ret
        else:
            s = payout_single(diff_home, line)
            if is_home:
                ret = odds if s == 2 else 1.0 if s == 1 else 0.0
            else:
                ret = 0.0 if s == 2 else 1.0 if s == 1 else odds
            total_ret += p * ret
    return total_ret

def exp_return_total(line, odds, is_over):
    total_ret = 0.0
    for (h,a), p in scores.items():
        tot = h + a
        if abs(line * 100 % 100) == 25 or abs(line * 100 % 100) == 75:
            low = math.floor(line)
            high = low + 0.5
            ret = 0.0
            for sub in [low, high]:
                s = payout_single(tot, sub)
                if is_over:
                    ret += (odds if s == 2 else 1.0 if s == 1 else 0.0) / 2
                else:
                    ret += (0.0 if s == 2 else 1.0 if s == 1 else odds) / 2
            total_ret += p * ret
        else:
            s = payout_single(tot, line)
            if is_over:
                ret = odds if s == 2 else 1.0 if s == 1 else 0.0
            else:
                ret = 0.0 if s == 2 else 1.0 if s == 1 else odds
            total_ret += p * ret
    return total_ret

def show_handicap(line):
    # 顯示分布：用兩個子盤平均
    win = push = lose = 0.0
    for (h,a), p in scores.items():
        d = h - a
        if abs(line * 100 % 100) == 25 or abs(line * 100 % 100) == 75:
            if line > 0: subs = [math.floor(line), math.floor(line) + 0.5]
            elif line < 0: subs = [math.ceil(line), math.ceil(line) - 0.5]
            else: subs = [line]
            for sub in subs:
                if d > sub: win += p/2
                elif d == sub: push += p/2
                else: lose += p/2
        else:
            if d > line: win += p
            elif d == line: push += p
            else: lose += p
    print(f"主讓 {line:+.2f}：贏 {win*100:.1f}% 走水 {push*100:.1f}% 輸 {lose*100:.1f}%")

def show_total(line):
    over = push = under = 0.0
    for (h,a), p in scores.items():
        t = h + a
        if abs(line * 100 % 100) == 25 or abs(line * 100 % 100) == 75:
            low = math.floor(line); high = low + 0.5
            for sub in [low, high]:
                if t > sub: over += p/2
                elif t == sub: push += p/2
                else: under += p/2
        else:
            if t > line: over += p
            elif t == line: push += p
            else: under += p
    print(f"大細 [{line:.2f}]：大 {over*100:.1f}% 走水 {push*100:.1f}% 細 {under*100:.1f}%")

hw = sum(p for (h,a),p in scores.items() if h>a)
dr = sum(p for (h,a),p in scores.items() if h==a)
aw = sum(p for (h,a),p in scores.items() if h<a)
print(f"\n1X2：主 {hw*100:.1f}% 公平 {1/hw:.2f} / 和 {dr*100:.1f}% / 客 {aw*100:.1f}%")

print("\n--- 亞洲讓球 ---")
for line in [-0.5, -0.25, 0, 0.25, 0.5]:
    show_handicap(line)
print("\n--- 亞洲大細 ---")
for line in [1.5, 2.0, 2.25, 2.5, 2.75, 3.0]:
    show_total(line)

print("\n--- 波膽 Top 5 ---")
for (h,a),p in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:5]:
    print(f"{h}-{a} {p*100:.2f}%")

print("\n--- EV：直接入盤口 + 賠率，程式自己平均兩個子盤 ---")
print("讓球例：買主 -0.25 就入 -0.25，買客 +0.25 就入主讓 -0.25 但選客")
print("大細例：買細 [2/2.5] 就入 2.25 選細")
kind = input("買咩？入 讓球 / 大細：")
line = f("盤口 (例 -0.25 / 2.25)：")
odds = f("賠率：")
if "讓" in kind:
    side = input("買主定客？入 主 / 客：")
    exp = exp_return_handicap(line, odds, side == "主")
else:
    side = input("買大定細？入 大 / 細：")
    exp = exp_return_total(line, odds, side == "大")
print(f"期望回報 {exp:.3f}，EV {(exp-1)*100:.1f}%")
if exp > 1.05:
    print("結論：EV>5%，可考慮，Rule 9：落注後唔加注、唔對沖、唔開第二注")
elif exp > 1:
    print("結論：EV正但細過5%，可買可唔買")
else:
    print("結論：EV負，唔買")
