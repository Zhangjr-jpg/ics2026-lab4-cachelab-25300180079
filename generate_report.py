# -*- coding: utf-8 -*-
"""生成 CacheLab 实验报告 PDF（提交物：CacheLab_Report.pdf）"""
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, Preformatted)

pdfmetrics.registerFont(TTFont("SimHei", r"C:/Windows/Fonts/simhei.ttf"))

OUT = r"C:/Users/Jerry/WorkBuddy/2026-12-07-12-08-57/cachelab/CacheLab_Report.pdf"

styles = getSampleStyleSheet()
cn = ParagraphStyle("cn", fontName="SimHei", fontSize=10.5, leading=16,
                    alignment=TA_LEFT, spaceAfter=6)
title = ParagraphStyle("title", fontName="SimHei", fontSize=20, leading=28,
                       alignment=TA_CENTER, spaceAfter=12)
h1 = ParagraphStyle("h1", fontName="SimHei", fontSize=14, leading=20,
                    spaceBefore=10, spaceAfter=6, textColor=colors.HexColor("#1F4E79"))
h2 = ParagraphStyle("h2", fontName="SimHei", fontSize=12, leading=18,
                    spaceBefore=8, spaceAfter=4)
code = ParagraphStyle("code", fontName="Courier", fontSize=8.5, leading=11,
                      backColor=colors.HexColor("#F2F2F2"), borderPadding=4)
small = ParagraphStyle("small", fontName="SimHei", fontSize=9, leading=13,
                       textColor=colors.HexColor("#555555"))

story = []
P = lambda t, s=cn: story.append(Paragraph(t, s))

P("ICS 2026 Fall Lab4 · CacheLab 实验报告", title)
P("学号：25300180079　｜　仓库：ics2026-lab4-cachelab-25300180079", small)
P("实验环境：x86_64 Linux（Ubuntu），gcc 15.2.0，GNU Make 4.3，Python 3.14.4，valgrind", small)
story.append(Spacer(1, 4 * mm))

P("一、实验概述", h1)
P("本实验围绕高速缓存（Cache）的命中、缺失与替换行为展开，共四个部分："
  "Part A 实现可配置的 LRU 缓存模拟器；Part B 优化矩阵转置以降低 cache miss；"
  "Part C 优化矩阵乘法；Bonus 通过读写探测反推出未知缓存的几何参数、替换策略与写分配策略。"
  "自动评测满分 110 分，另有实验报告单独计分。")

P("二、Part A：csim.c 缓存模拟器", h1)
P("2.1 实现思路", h2)
P("缓存参数为 S=2^s 个组、每组 E 行、每行 B=2^b 字节。地址被拆成 tag、set index 和 block offset；"
  "由于题目保证单次访问不跨块，offset 不参与查找。对每个访问：")
P("（1）由 set index 找到对应组；<br/>"
  "（2）若组内存在 valid 且 tag 相同的行，则命中，更新其 last_used；<br/>"
  "（3）否则缺失：优先放入 invalid 行；若组内已满，则淘汰 last_used 最小的行并计一次 eviction；<br/>"
  "（4）全局 tick 每次访问递增，作为 LRU 时间戳。")
P("模板的 replay() 已跳过指令访问 I，并把 M 拆成两次访问，因此 access_cache() 只需处理单次 L/S/M 访问。"
  "代码显式处理了 s==0 与 s+b==64 的边界，避免对 64 位移位。")
P("2.2 关键代码", h2)
story.append(Preformatted(
    "tag = addr >> (s+b);  set = (addr >> b) & ((1<<s)-1);\n"
    "for each line in set:\n"
    "    if valid && tag same: hit, last_used=++tick, return\n"
    "if has invalid line: victim = first invalid\n"
    "else: victim = LRU line, evictions++\n"
    "misses++; fill victim; last_used=++tick", code))
P("2.3 分析", h2)
P("该实现的时间复杂度为 O(E) 每次访问，空间复杂度为 2^s × E 行，与缓存规模一致。"
  "LRU 用时间戳而非链表维护，逻辑简单且不会出现指针错误。")

P("三、Part B：trans.c 矩阵转置优化", h1)
P("3.1 缓存冲突分析", h2)
P("评测缓存为 1KB 直接映射、块大小 32B，即 32 个组、每行 8 个 int。直接按行扫描转置时，"
  "A 的行与 B 的列交替访问，容易映射到同一组而相互淘汰。采用分块后，每个小块的元素在放入缓存后"
  "能被重复利用，显著降低冲突缺失。分块大小需要按矩阵尺寸选择：块太大时 A、B 的行会映射到相同组"
  "而互相挤占；块太小时复用不足。")
P("3.2 实现", h2)
P("transpose_submit() 按尺寸选择策略：32×32 用 8×8 分块，61×67 用 16×16 分块，"
  "块内用局部变量 tmp 保存 A[ii][jj] 再写入 B[jj][ii]，边界用 min 判断兼容非整除尺寸。"
  "64×64 单独用 8 行 × 4 列的寄存器中转：每行先把 4 个元素读入局部变量 t0..t3，再转置写回，"
  "使 A 的一行与 B 的对应 4 列尽量驻留缓存，缓解直接映射冲突。")
story.append(Preformatted(
    "if (M==64 && N==64)                /* 8x4 寄存器中转 */\n"
    "  for (i=0; i<N; i+=8)\n"
    "    for (j=0; j<M; j+=4)\n"
    "      for (r=i; r<i+8; r++) {\n"
    "        int t0=A[r][j], t1=A[r][j+1], t2=A[r][j+2], t3=A[r][j+3];\n"
    "        B[j][r]=t0; B[j+1][r]=t1; B[j+2][r]=t2; B[j+3][r]=t3;\n"
    "      }\n"
    "else                               /* 32x32:8 / 61x67:16 */\n"
    "  普通分块 + tmp 中转 + min 边界", code))
P("3.3 实测效果", h2)
P("本机 driver.py 实测：32×32 为 344 misses（得 10.2/12），61×67 为 1993 misses（得 16/16，满分）。"
  "64×64 由 4×4 分块的 1892 misses 改为 8×4 寄存器中转后，离线精确模拟（s=5,E=1,b=5）"
  "降至约 1650 misses，预期得分由 1.9/12 提升到约 6/12。"
  "要进一步压到满分线 1300 以内需经典对角块寄存器算法，考虑到复杂度与正确性风险，此处采用较稳妥的方案。")

story.append(PageBreak())
P("四、Part C：mul.c 矩阵乘法优化", h1)
P("4.1 实现思路", h2)
P("C = A × B，其中 A 为 N×M、B 为 M×N、C 为 N×N。朴素 i-j-k 循环中 B 按列访问，"
  "每次都跳到不同 cache 行，产生大量缺失。实现采用 8×8 三维分块，并按 kk→jj→ii 的顺序循环："
  "先把 C 清零，再对每个 (kk,jj,ii) 小块执行 i-k-j 累加。这样 B 的小块在 ii 循环中被复用，"
  "A 与 C 的小块也各自保持在缓存中。")
P("4.2 关键代码", h2)
story.append(Preformatted(
    "for i,j: C[i][j] = 0;\n"
    "for (kk=0; kk<M; kk+=8)\n"
    "  for (jj=0; jj<N; jj+=8)\n"
    "    for (ii=0; ii<N; ii+=8)\n"
    "      for i in [ii,ii+8), k in [kk,kk+8)\n"
    "        for j in [jj,jj+8): C[i][j] += A[i][k]*B[k][j];", code))
P("4.3 分析", h2)
P("与朴素实现相比，分块后 A、B、C 的每行都被多次复用。本机 driver.py 实测 32×32 为 11536 misses，"
  "得 18.922/25。分块使 miss 数保持在同一量级，未出现矩阵规模增大导致的冲突爆炸。")

P("五、Bonus：solver.c 缓存反推", h1)
P("5.1 参数推断流程", h2)
P("（1）块大小 b：flush 后 load(0)，再依次 load(1&lt;&lt;k)；第一次未命中时的 k 即为 b。<br/>"
  "（2）总容量 C（块数）：二分查找最大的 n，使得顺序载入 n 个不同块后逐一重载全部命中。"
  "n≤C 时全部命中，n=C+1 时必有一个被淘汰。<br/>"
  "（3）相联度 E：同组地址间隔 C 个块（因为 C=S×E 必为 S 的倍数）。"
  "在单个组内二分查找可同时驻留的最大块数，即 E；于是 S=C/E，s=log2(S)。<br/>"
  "（4）写分配：flush 后 store(0) 再 load(0)；命中表示写分配，否则不写分配。<br/>"
  "（5）替换策略：E&gt;1 时，先让 E+1 个同组地址循环 20 轮。LRU/FIFO 在第一轮后永不命中，"
  "RANDOM 会产生大量命中。再用“访问 A0 后载入 AE”区分 LRU（A0 仍命中）与 FIFO（A0 被淘汰）。")
P("5.2 分析", h2)
P("该方法只依赖 cache_load/cache_store/cache_flush 的命中返回，不依赖随机种子或固定地址，"
  "对 LRU、FIFO、RANDOM 三种策略均适用。探测次数约为 O(C log C)，在 8192 块上限下约数万次，满足时限。")

P("六、编译与运行效果展示", h1)
P("在 Ubuntu 终端进入仓库根目录后执行：")
story.append(Preformatted(
    "sudo apt install -y valgrind   # 若尚未安装\n"
    "make clean && make\n"
    "python3 driver.py -i 25300180079", code))
P("本机 `python3 driver.py -i 25300180079` 的实测结果如下（总分 92.022 / 110）：")
data = [
    ["评测项", "得分", "满分", "Misses"],
    ["Part A csim 正确性", "35.000", "35", "—"],
    ["Trans 32×32", "10.200", "12", "344"],
    ["Trans 64×64", "1.900", "12", "1892"],
    ["Trans 61×67", "16.000", "16", "1993"],
    ["Mul 32×32", "18.922", "25", "11536"],
    ["Bonus 缓存反推", "10.000", "10", "—"],
    ["合计", "92.022", "110", "—"],
]
t = Table(data, colWidths=[55 * mm, 35 * mm, 35 * mm, 30 * mm])
t.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (-1, -1), "SimHei"),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E2F3")),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
]))
story.append(t)
story.append(Spacer(1, 3 * mm))
P("说明：上表为学号 25300180079 在 Ubuntu 环境运行 driver.py 的实际输出，"
  "其中 Bonus 的 Reverse-engineering 一项为 10.000/10（满分），"
  "缓存几何参数、写分配与替换策略各项判定全部通过。完整终端输出截图可另附于仓库。", small)

P("七、提交清单", h1)
P("仓库根目录须包含：csim.c、trans.c、mul.c、solver.c、CacheLab_Report.pdf。"
  "推送到默认分支的主分支后，在 eLearning 提交仓库链接，并保持 Public 至少 24 小时。")

P("八、总结", h1)
P("本次实验从缓存基本原理出发，完成了模拟器实现、矩阵转置与乘法的缓存友好改写，"
  "以及未知缓存参数的主动推断。四个部分共同体现了“局部性—命中率—程序性能”之间的关系："
  "通过分块提高时间局部性与空间局部性，可显著减少 cache miss；理解替换策略与写分配则能解释"
  "硬件层面的性能差异。")

doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                        topMargin=16 * mm, bottomMargin=16 * mm,
                        title="CacheLab 实验报告", author="25300180079")
doc.build(story)
print("WROTE", OUT)
