# -*- coding: utf-8 -*-
"""
把示波器照片排成 A4 打印版 PDF：每页两对，每对两张横排（左：时域波形，右：李萨如图），
一对图下面只标一个名称（如「单倍周期」），不再逐张编号。

用法：
    python make_figures_pdf.py            # 生成 用非线性电路研究混沌现象_图集.pdf
    python make_figures_pdf.py --preview  # 同时输出每页的 PNG 预览

想增删图或改名称，只改下面的 ROWS 列表即可。
注意：名称里不要用 $...$ 数学模式，否则 matplotlib 会丢掉中文。
"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import rcParams
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.font_manager as fm
from PIL import Image

IMG_DIR = '图片'

# ---------- 每对：(名称, 左图, 右图)，顺序即打印顺序 ----------
ROWS = [
    ('单倍周期',  '单倍周期.jpg',        '李萨如 单倍周期.jpg'),
    ('2 倍周期',  '2倍周期.jpg',         '李萨如 2倍周期.jpg'),
    ('3 倍周期',  '3倍周期.jpg',         '李萨如 3倍周期.jpg'),
    ('4 倍周期',  '4倍周期.jpg',         '李萨如 4倍周期.jpg'),
    ('单吸引子',  '单吸引子.jpg',        '李萨如 单吸引子.jpg'),
    ('双吸引子',  '双吸引子.jpg',        '李萨如 双吸引子.jpg'),
]

OUT_PDF = '用非线性电路研究混沌现象_图集.pdf'
A4_IN = (8.27, 11.69)        # A4 / 英寸
PAGE_MARGIN_X = 0.30         # 页面左右边距
PAIR_GAP = 0.22              # 同一对内两张图之间的缝隙
CAP_GAP = 0.16               # 图与名称之间的空隙
CAP_H = 0.30                 # 名称占高
CAP_FONTSIZE = 13
ROWS_PER_PAGE = 2

# ---------- 中文字体 ----------
_installed = {f.name for f in fm.fontManager.ttflist}
_cjk = next((f for f in ['SimSun', 'STSong', 'Noto Serif SC', 'SimHei',
                         'Microsoft YaHei'] if f in _installed), 'DejaVu Sans')
rcParams['font.family'] = ['Times New Roman', _cjk, 'DejaVu Sans']
rcParams['mathtext.fontset'] = 'stix'
rcParams['axes.unicode_minus'] = False


def pair_ratios():
    """每对图的 高/宽 比值。"""
    ratios = []
    for _, left, right in ROWS:
        ratios.append([Image.open(os.path.join(IMG_DIR, p)).height /
                       Image.open(os.path.join(IMG_DIR, p)).width
                       for p in (left, right)])
    return ratios


def uniform_height(ratios):
    """所有图等高时，由最宽的一对决定公共高度。"""
    usable_w = A4_IN[0] - 2 * PAGE_MARGIN_X - PAIR_GAP
    widest = max(sum(1 / r for r in row) for row in ratios)
    return usable_w / widest


def make_page(rows, ratios, h):
    """一页排两对图：每对等高、横排，名称居中写在整对图的下方。"""
    fig = plt.figure(figsize=A4_IN)
    block_h = h + CAP_GAP + CAP_H

    for k, (row, row_ratios) in enumerate(zip(rows, ratios)):
        name, left, right = row
        # 每行在页面的上/下半页中居中
        y_center = A4_IN[1] * (0.75 - 0.5 * k)
        top = y_center + block_h / 2
        widths = [h / r for r in row_ratios]
        total_w = sum(widths) + PAIR_GAP
        x0 = (A4_IN[0] - total_w) / 2

        x = x0
        for path, w in zip((left, right), widths):
            img = Image.open(os.path.join(IMG_DIR, path)).convert('RGB')
            ax = fig.add_axes([x / A4_IN[0], (top - h) / A4_IN[1],
                               w / A4_IN[0], h / A4_IN[1]])
            ax.imshow(img, interpolation='lanczos')
            ax.set_axis_off()
            x += w + PAIR_GAP

        # 名称写在整对图的中线上（不是单张图下面）
        fig.text((x0 + x0 + total_w - PAIR_GAP) / 2 / A4_IN[0],
                 (top - h - CAP_GAP - 0.04) / A4_IN[1],
                 name, ha='center', va='center', fontsize=CAP_FONTSIZE)
    return fig


def main():
    preview = '--preview' in sys.argv
    missing = [p for _, left, right in ROWS for p in (left, right)
               if not os.path.exists(os.path.join(IMG_DIR, p))]
    if missing:
        print('缺少图片：', missing)
        return 1

    ratios = pair_ratios()
    h = uniform_height(ratios)

    pages = [ROWS[i:i + ROWS_PER_PAGE] for i in range(0, len(ROWS), ROWS_PER_PAGE)]
    r_pages = [ratios[i:i + ROWS_PER_PAGE] for i in range(0, len(ratios), ROWS_PER_PAGE)]

    with PdfPages(OUT_PDF) as pdf:
        for n, (page_rows, page_ratios) in enumerate(zip(pages, r_pages), 1):
            fig = make_page(page_rows, page_ratios, h)
            pdf.savefig(fig, dpi=300)          # 位图以 300 dpi 嵌入
            if preview:
                fig.savefig(f'preview_page{n}.png', dpi=110)
            plt.close(fig)

    n_img = 2 * len(ROWS)
    print(f'已生成 {OUT_PDF}（{len(pages)} 页，共 {n_img} 张图，图高 {h:.2f} in）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
