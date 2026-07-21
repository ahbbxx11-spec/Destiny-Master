import sys, json, subprocess
output = subprocess.check_output(['/Users/Apple/Desktop/命理大师项目/fortune-master-skill/venv/bin/python', '/Users/Apple/Desktop/命理大师项目/fortune-master-skill/scripts/ziwei_calc.py', "1991-11-25 16:30", "男"])
data = json.loads(output)
for p in data['palaces']:
    if p['name'] in ['命宫', '财帛', '官禄']:
        print(f"{p['name']} ({p['earthlyBranch']}): {[s['name'] for s in p['majorStars']]} {[s['name'] for s in p['minorStars']]} {[s['name'] for s in p['adjectiveStars']]}")
