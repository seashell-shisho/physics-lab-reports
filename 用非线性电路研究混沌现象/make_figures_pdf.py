# -*- coding: utf-8 -*-
"""
把实验照片和作图排成 A4 打印版 PDF。

- 成对的照片（左：时域波形，右：李萨如图）横排、等高，一对图下面只标一个名称（如「单倍周期」）；
- 单张的数据图（二次映射分岔图）单独占一页，居中排布；
- 每页排 2 行（图 + 名称），行在页面内上下均分。

用法：
    python make_figures_pdf.py            # 生成 用非线性电路研究混沌现象_图集.pdf
    python make_figures_pdf.py --preview  # 同时输出每页的 PNG 预览

想增删图或改名称，只改下面的 PAGES 列表即可。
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

# ---------- 每页一个列表；每行要么是一对图，要么是单张图 ----------
#   一对图：('名称', '左图', '右图')
#   单张图：('名称', '图')
PAGES = [
    [('单倍周期',  '单倍周期.jpg',        '李萨如 单倍周期.jpg'),
     ('2 倍周期',  '2倍周期.jpg',         '李萨如 2倍周期.jpg')],

    [('3 倍周期',  '3倍周期.jpg',         '李萨如 3倍周期.jpg'),
     ('4 倍周期',  '4倍周期.jpg',         '李萨如 4倍周期.jpg')],

    [('单吸引子',  '单吸引子.jpg',        '李萨如 单吸引子.jpg'),
     ('双吸引子',  '双吸引子.jpg',        '李萨如 双吸引子.jpg')],

    [('倍周期分岔图', '图2_混沌_k-x分岔图.png')],
]

OUT_PDF = '用非线性电路研究混沌现象_图集.pdf'
A4_IN = (8.27, 11.69)        # A4 / 英寸
PAGE_MARGIN_X = 0.30         # 页面左右边距
PAIR_GAP = 0.22              # 同一对内两张图之间的缝隙
CAP_GAP = 0.16               # 图与名称之间的空隙
CAP_H = 0.30                 # 名称占高
CAP_FONTSIZE = 13
SINGLE_MAX_H = 6.5           # 单张图的最大高度（英寸）

# ---------- 中文字体 ----------
_installed = {f.name for f in fm.fontManager.ttflist}
_cjk = next((f for f in ['SimSun', 'STSong', 'Noto Serif SC', 'SimHei',
                         'Microsoft YaHei'] if f in _installed), 'DejaVu Sans')
rcParams['font.family'] = ['Times New Roman', _cjk, 'DejaVu Sans']
rcParams['mathtext.fontset'] = 'stix'
rcParams['axes.unicode_minus'] = False


def img_path(p):
    """图片可能在「图片/」目录下，也可能就在实验目录下。"""
    return p if os.path.exists(p) else os.path.join(IMG_DIR, p)


def ratio(p):
    im = Image.open(img_path(p))
    return im.height / im.width          # 高/宽


def is_pair(row):
    return len(row) == 3


def pair_ratios():
    """所有成对图行的 高/宽 比值。"""
    return [[ratio(p) for p in row[1:]] for page in PAGES for row in page if is_pair(row)]


def uniform_height(ratios):
    """成对图统一等高：由最宽的一对决定公共高度。"""
    usable_w = A4_IN[0] - 2 * PAGE_MARGIN_X - PAIR_GAP
    widest = max(sum(1 / r for r in row) for row in ratios)
    return usable_w / widest


def layout_row(row, h_pair):
    """返回 (名称, [(图片路径, 宽, 高), ...])。"""
    if is_pair(row):
        name, left, right = row
        return name, [(p, h_pair / ratio(p), h_pair) for p in (left, right)]
    name, path = row
    r = ratio(path)
    w = min(A4_IN[0] - 2 * PAGE_MARGIN_X, SINGLE_MAX_H / r)
    return name, [(path, w, w * r)]


def make_page(rows, h_pair):
    """一页排若干行：每行在页面内上下均分，行内图片水平居中。"""
    fig = plt.figure(figsize=A4_IN)
    n_rows = len(rows)

    for k, row in enumerate(rows):
        name, imgs = layout_row(row, h_pair)
        block_h = max(h for _, _, h in imgs) + CAP_GAP + CAP_H
        y_center = A4_IN[1] * (1 - (k + 0.5) / n_rows)
        top = y_center + block_h / 2

        total_w = sum(w for _, w, _ in imgs) + PAIR_GAP * (len(imgs) - 1)
        x0 = (A4_IN[0] - total_w) / 2
        x = x0

        for path, w, h in imgs:
            img = Image.open(img_path(path)).convert('RGB')
            ax = fig.add_axes([x / A4_IN[0], (top - h) / A4_IN[1],
                               w / A4_IN[0], h / A4_IN[1]])
            ax.imshow(img, interpolation='lanczos')
            ax.set_axis_off()
            x += w + PAIR_GAP

        # 名称写在整行图的中线上
        row_h = max(h for _, _, h in imgs)
        fig.text((x0 + total_w / 2) / A4_IN[0],
                 (top - row_h - CAP_GAP - 0.04) / A4_IN[1],
                 name, ha='center', va='center', fontsize=CAP_FONTSIZE)
    return fig


def main():
    preview = '--preview' in sys.argv
    missing = [p for page in PAGES for row in page for p in row[1:]
               if not os.path.exists(img_path(p))]
    if missing:
        print('缺少图片：', missing)
        return 1

    h_pair = uniform_height(pair_ratios())

    with PdfPages(OUT_PDF) as pdf:
        for n, page in enumerate(PAGES, 1):
            fig = make_page(page, h_pair)
            pdf.savefig(fig, dpi=300)          # 位图以 300 dpi 嵌入
            if preview:
                fig.savefig(f'preview_page{n}.png', dpi=110)
            plt.close(fig)

    n_img = sum(len(row) - 1 for page in PAGES for row in page)
    print(f'已生成 {OUT_PDF}（{len(PAGES)} 页，共 {n_img} 张图，成对图高 {h_pair:.2f} in）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
