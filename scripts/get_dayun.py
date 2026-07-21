import sys, json
from lunar_python import Solar

solar = Solar.fromYmdHms(1991, 11, 25, 16, 30, 0)
lunar = solar.getLunar()
eight_char = lunar.getEightChar()
yun = eight_char.getYun(1) # 1 for male

print("Start age:", yun.getStartAge())
print("Start year:", yun.getStartSolarYear())

da_yun_list = yun.getDaYun()
for i in range(10): # print first 10
    dy = da_yun_list[i]
    print(f"Age {dy.getStartAge()}-{dy.getStartAge()+9} (Year {dy.getStartSolarYear()}): {dy.getGanZhi()}")
