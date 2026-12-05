import math

def poisson(k, lam):
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

def f(t):
    return float(input(t))

print("=== V3：8條+Rule9，全部用數字計，唔估 ===")
print("--- 1. 近況：近10場，唔用5場揀窗口 ---")
hs = f("主隊近10場場均入球：")
hc = f("主隊近10場場均失球：")
aws = f("客隊近10場場均入球：")
awc = f("客隊近10場場均失球：")

print("--- 2. 對賽：近5次對賽，入數字 ---")
print("例：對賽總入球高過2.5就入+0.10，低就入-0.10，冇就入0")
h2h = f("對賽調整，主+客一齊加多少 (例 0 / 0.10 / -0.10)：")

print("--- 3. 主客：唔用總數，要分主客 ---")
print("例：主隊主場入球比總數多0.2就入+0.20")
home_split = f("主隊主場加成：")
away_split = f("客隊作客加成 (作客差就入負數)：")

print("--- 4. 場地天氣：唔寫晴/雨，要入數字 ---")
print("晴0，雨-0.10，凍-0.05，大風-0.15")
w_home = f("天氣對主隊：")
w_away = f("天氣對客隊：")

print("--- 5. 陣容傷停：唔寫缺邊個，要入數字 ---")
print("缺主力前鋒-0.20，缺主力後衛令對手+0.20")
line_home = f("主隊陣容對主隊入球：")
line_away = f("客隊陣容對客隊入球：")
def_home = f("主隊後衛傷停，令客隊加多少：")
def_away = f("客隊後衛傷停，令主隊加多少：")

print("--- 6. 戰意：唔估，入數字 ---")
print("要搶分+0.10，無慾無求-0.10，正常0")
mot_home = f("主隊戰意：")
mot_away = f("客隊戰意：")

home_adv = f("主場優勢 (一般0.15)：")

# 公式：全部相加，冇一個估
lam_home = max(0.05, ((hs + awc)/2) + home_adv + h2h + home_split + w_home + line_home + def_away + mot_home)
lam_away = max(0.05, ((aws + hc)/2) + h2h + away_split + w_away + line_away + def_home + mot_away)

print(f"\nλ：主 {lam_home:.2f} 客 {lam_away:.2f} 總 {lam_home+lam_away:.2f}")

hw = dr = aw = o15 = o25 = o35 = 0
hm05 = ap05 = hm1 = ap1 = d1 = 0
scores = {}
for h in range(11):
    for a in range(11):
        p = poisson(h, lam_home) * poisson(a, lam_away)
        scores[(h,a)] = p
        if h > a: hw += p
        elif h == a: dr += p
        else: aw += p
        if h+a > 1.5: o15 += p
        if h+a > 2.5: o25 += p
        if h+a > 3.5: o35 += p
        if h > a: hm05 += p
        else: ap05 += p
        if h-a >= 2: hm1 += p
        elif h-a == 1: d1 += p
        else: ap1 += p

print("\n--- 1X2 ---")
print(f"主 {hw*100:.1f}% 公平 {1/hw:.2f} / 和 {dr*100:.1f}% 公平 {1/dr:.2f} / 客 {aw*100:.1f}% 公平 {1/aw:.2f}")
print("\n--- 讓球 ---")
print(f"主 -0.5 {hm05*100:.1f}% 公平 {1/hm05:.2f}")
print(f"客 +0.5 {ap05*100:.1f}% 公平 {1/ap05:.2f}")
print(f"主 -1 贏 {hm1*100:.1f}% 走水 {d1*100:.1f}% 輸 {ap1*100:.1f}%")
print("\n--- 大細 ---")
print(f"大1.5 {o15*100:.1f}% / 細1.5 {(1-o15)*100:.1f}%")
print(f"大2.5 {o25*100:.1f}% 公平 {1/o25:.2f} / 細2.5 {(1-o25)*100:.1f}% 公平 {1/(1-o25):.2f}")
print(f"大3.5 {o35*100:.1f}% / 細3.5 {(1-o35)*100:.1f}%")
print("\n--- 波膽 Top 5 ---")
for (h,a),p in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:5]:
    print(f"{h}-{a} {p*100:.2f}%")

print("\n--- 8. 賠率 EV + 9. 鎖死規則 ---")
odds = f("買到嘅賠率 (唔買入0)：")
prob = f("上面嗰個概率入0-1 (例0.63)：")
if odds > 0 and prob > 0:
    ev = (prob*odds-1)*100
    print(f"EV {ev:.2f}%")
    if ev > 5:
        print("結論：EV>5% 先考慮，Rule 9：落注後唔加注、唔對沖、唔開第二注")
    elif ev > 0:
        print("結論：EV正但細過5%，可買可唔買，唔好大注")
    else:
        print("結論：EV負，唔買")
else:
    print("冇賠率，唔計EV")
