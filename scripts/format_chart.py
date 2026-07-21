import subprocess
import json

bazi_out = subprocess.check_output(['/Users/Apple/Desktop/命理大师项目/fortune-master-skill/venv/bin/python', '/Users/Apple/Desktop/命理大师项目/fortune-master-skill/scripts/bazi_calc.py', '1991-11-25 16:30', '男'])
ziwei_out = subprocess.check_output(['/Users/Apple/Desktop/命理大师项目/fortune-master-skill/venv/bin/python', '/Users/Apple/Desktop/命理大师项目/fortune-master-skill/scripts/ziwei_calc.py', '1991-11-25 16:30', '男'])

bazi = json.loads(bazi_out)
ziwei = json.loads(ziwei_out)

print("### 八字排盘 (Bazi)")
print("| | 年柱 | 月柱 | 日柱 (日主) | 时柱 |")
print("|---|---|---|---|---|")
bz = bazi['bazi']
print(f"| **天干** | {bz['year'][0]} | {bz['month'][0]} | **{bz['day'][0]}** | {bz['time'][0]} |")
print(f"| **地支** | {bz['year'][1]} | {bz['month'][1]} | {bz['day'][1]} | {bz['time'][1]} |")

wx = bazi['wuxing']
print(f"| **五行** | {wx['year']} | {wx['month']} | {wx['day']} | {wx['time']} |")

print("\n### 紫微斗数十二宫 (Ziwei)")
for p in ziwei['palaces']:
    majors = [s['name'] + (s['mutagen'] if s.get('mutagen') else '') for s in p['majorStars']]
    minors = [s['name'] for s in p['minorStars']]
    print(f"- **{p['name']}宫 ({p['heavenlyStem']}{p['earthlyBranch']})**: 主星 [{','.join(majors) if majors else '空宫'}], 辅星 [{','.join(minors) if minors else '无'}]")
