#!/usr/bin/env python3
"""確認 b5_twse_result.js 內嵌的 computeGroups 與 groups.js 一字不差（修改時兩邊要一起改）。"""
import os
d = os.path.dirname(os.path.abspath(__file__))
g = open(f"{d}/groups.js", encoding="utf-8").read(); g = g[:g.index("if(typeof module")].rstrip()
b = open(f"{d}/b5_twse_result.js", encoding="utf-8").read()
s = g[g.index("function computeGroups"):]
print("同步" if s in b else "不同步：b5_twse_result.js 內的 computeGroups 與 groups.js 不一致")
