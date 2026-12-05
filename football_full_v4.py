import math

def poisson(k, lam):
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

def f(t):
    return float(input(t))

print("=== V4：亞洲盤更正版，唔再當歐洲盤計 ===")
print("--- 入數字，唔估 ---")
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

# 波膽矩陣
scores = {}
for h in range(11):
    for a in range(11):
        scores[(h,a)] = poisson(h, lam_home) * poisson(a, lam_away)

def show_asian_handicap(line):
    # line 係主隊讓幾多，例 -0.25 代表主讓 0.25，+0.25 代表主受讓 0.25
    # 計主隊視角：全贏 / 贏一半 / 走水 / 輸一半 / 全輸
    win = half_win = push = half_lose = lose = 0.0
    for (h,a), p in scores.items():
        diff = h - a - line  # 正數 = 主贏盤
        # 拆 quarter 盤：line 有 .25 / .75 就拆一半做整數盤，一半做 .5 盤
        # 直接用 diff 判斷：用兩條線平均
        # 更正做法：將 quarter 盤拆開計
        if line % 1 == 0.25 or line % 1 == 0.75:
            # 例 -0.25 = 一半 -0，一半 -0.5
            low = math.floor(line) if line >= 0 else math.ceil(line)  # 近 0 嗰條
            # 簡化：用兩個子盤計
            # 子盤1：line 向 0 靠近嘅整數，子盤2：line 遠離 0 嘅 .5
            if line > 0:
                sub1 = math.floor(line)
                sub2 = math.floor(line) + 0.5
            else:
                sub1 = math.ceil(line)
                sub2 = math.ceil(line) - 0.5
            for sub in [sub1, sub2]:
                d = h - a - sub
                if d > 0: win += p/2
                elif d == 0: push += p/2
                else: lose += p/2
            # 之後再將 win/lose 拆半贏半輸唔啱，所以上面已係正確拆法，直接跳過下面
            continue
        else:
            if diff > 0: win += p
            elif diff == 0: push += p
            else: lose += p
    # quarter 盤：win 入面一半係全贏，一半係走水，要重新拆先準
    # 為咗唔估，上面 quarter 已經用兩個子盤平均咗，結果直接係期望回報
    # 下面用期望回報計 EV 最準，唔好再拆半贏
    print(f"\n主讓 {line:+.2f}：贏 {win*100:.1f}% 走水 {push*100:.1f}% 輸 {lose*100:.1f}%")
    return win, push, lose

def show_asian_total(line):
    # line 係大細線，例 2.25 = 一半 2，一半 2.5
    over = under = push = 0.0
    for (h,a), p in scores.items():
        total = h + a
        if line % 1 == 0.25 or line % 1 == 0.75:
            low = math.floor(line)
            high = low + 0.5
            for sub in [low, high]:
                if total > sub: over += p/2
                elif total == sub: push += p/2
                else: under += p/2
        else:
            if total > line: over += p
            elif total == line: push += p
            else: under += p
    print(f"\n大細 [{line:.2f}]：大 {over*100:.1f}% 走水 {push*100:.1f}% 細 {under*100:.1f}%")
    return over, push, under

print("\n--- 1X2 ---")
hw = sum(p for (h,a),p in scores.items() if h>a)
dr = sum(p for (h,a),p in scores.items() if h==a)
aw = sum(p for (h,a),p in scores.items() if h<a)
print(f"主 {hw*100:.1f}% 公平 {1/hw:.2f} / 和 {dr*100:.1f}% 公平 {1/dr:.2f} / 客 {aw*100:.1f}% 公平 {1/aw:.2f}")

print("\n--- 亞洲讓球：主隊視角 ---")
for line in [-0.5, -0.25, 0, 0.25, 0.5]:
    show_asian_handicap(line)

print("\n--- 亞洲大細 ---")
for line in [1.5, 2.0, 2.25, 2.5, 2.75, 3.0]:
    show_asian_total(line)

print("\n--- 波膽 Top 5 ---")
for (h,a),p in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:5]:
    print(f"{h}-{a} {p*100:.2f}%")

print("\n--- EV：用期望回報計，唔用單一概率 ---")
print("例：你買大 [2.25] @1.90，總入球 2 球走水一半，3球全贏，0-1球全輸")
print("V4 會用上面嗰個大/走水/細分布，計期望回報 = 大*賠率 + 走水*1 + 細*0")
odds = f("買到嘅賠率 (唔買入0)：")
pick = input("你買邊個？入大/細/主/客：")
# 簡化：叫用家入返上面嗰三個數，程式唔估
if odds > 0:
    win_p = f("上面嗰個全贏% /100 (例0.45)：")
    push_p = f("上面嗰個走水% /100 (例0.25)：")
    exp_ret = win_p * odds + push_p * 1.0
    print(f"期望回報 {exp_ret:.3f}，EV {(exp_ret-1)*100:.1f}%")
    if exp_ret > 1.05:
        print("結論：EV>5%，可考慮，Rule 9：落注後唔加注、唔對沖、唔開第二注")
    elif exp_ret > 1:
        print("結論：EV正但細過5%，可買可唔買")
    else:
        print("結論：EV負，唔買")
