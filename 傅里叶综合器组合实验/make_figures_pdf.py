# -*- coding: utf-8 -*-
"""
傅里叶综合器组合实验 —— 示波器波形照片 A4 图集。

顺序（按用户确认）：
    一、不同频率正弦波的叠加（5 张，一页）
    二、基本波形观测与吉布斯现象（4 张，一页）
    三、波形合成（3 张，一页）
    四、李萨如图形（9 张，连续两页，5 + 4）

第 1、4 页每页 5 张，原图上下留白太多；这两页的照片会先裁掉
上下桌面/背景（保留示波器屏幕与面板），再按 2 列 × 3 行排，
单张明显放大。其余页面保留原始竖幅照片。

用法：
    python make_figures_pdf.py            # 生成 傅里叶综合器组合实验_图集.pdf
    python make_figures_pdf.py --preview  # 同时输出 preview_pageN.png 供检查

图注只用文件名信息，不臆造频率比 / 相位。图注中不要使用 $...$。
"""

import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import rcParams
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
import matplotlib.font_manager as fm
from PIL import Image

BASE = Path(__file__).resolve().parent
OUT_PDF = BASE / '傅里叶综合器组合实验_图集.pdf'

# ---------- 页面与图注（顺序即打印顺序） ----------
PAGES = [
    {
        'heading': '一、不同频率正弦波的叠加',
        'crop': True,
        'figures': [
            ('不同频正弦波叠加1.jpg', '图 1  不同频正弦波叠加（1）'),
            ('不同频正弦波叠加2.jpg', '图 2  不同频正弦波叠加（2）'),
            ('不同频正弦波叠加3.jpg', '图 3  不同频正弦波叠加（3）'),
            ('不同频正弦波叠加4.jpg', '图 4  不同频正弦波叠加（4）'),
            ('不同频正弦波叠加5.jpg', '图 5  不同频正弦波叠加（5）'),
        ],
    },
    {
        'heading': '二、基本波形观测与吉布斯现象',
        'figures': [
            ('三角波.jpg', '图 6  三角波'),
            ('锯齿波.jpg', '图 7  锯齿波'),
            ('全波整流.jpg', '图 8  全波整流'),
            ('方波图像观测吉布斯现象.jpg', '图 9  方波图像观测吉布斯现象'),
        ],
    },
    {
        'heading': '三、波形合成',
        'figures': [
            ('三角波+正弦波.jpg', '图 10  三角波+正弦波'),
            ('三角波+方波.jpg', '图 11  三角波+方波'),
            ('锯齿波+方波.jpg', '图 12  锯齿波+方波'),
        ],
    },
    {
        'heading': '四、李萨如图形（1/2）',
        'crop': True,
        'figures': [
            ('李萨如1.jpg', '图 13  李萨如图形（1）'),
            ('李萨如2.jpg', '图 14  李萨如图形（2）'),
            ('李萨如3.jpg', '图 15  李萨如图形（3）'),
            ('李萨如4.jpg', '图 16  李萨如图形（4）'),
            ('李萨如5.jpg', '图 17  李萨如图形（5）'),
        ],
    },
    {
        'heading': '四、李萨如图形（2/2）',
        'figures': [
            ('李萨如6.jpg', '图 18  李萨如图形（6）'),
            ('李萨如7.jpg', '图 19  李萨如图形（7）'),
            ('李萨如8.jpg', '图 20  李萨如图形（8）'),
            ('李萨如9.jpg', '图 21  李萨如图形（9）'),
        ],
    },
]

# ---------- A4 版式（英寸） ----------
A4_W, A4_H = 8.27, 11.69
SIDE = 0.42                       # 左右页边距
CONTENT_TOP = A4_H - 1.02         # 分类标题下面那条线以下的可用区顶部
CONTENT_BOTTOM = 0.45
CONTENT_H = CONTENT_TOP - CONTENT_BOTTOM
CONTENT_W = A4_W - 2 * SIDE
GAP_X = 0.18                      # 列间距
GAP_Y = 0.24                      # 行间距
CAP_H = 0.32                      # 每张图下方图注占高

# 5 张一页时用的方形裁剪框（相对原图宽高的比例）：
# 去掉上下桌面/背景，保留示波器屏幕与面板。
CROP_BOX = (0.08, 0.185, 0.92, 0.815)

# ---------- 中文字体 ----------
_installed = {f.name for f in fm.fontManager.ttflist}
_cjk = next((f for f in ['SimSun', 'STSong', 'Noto Serif SC', 'SimHei',
                         'Microsoft YaHei'] if f in _installed), 'DejaVu Sans')
rcParams['font.family'] = ['Times New Roman', _cjk, 'DejaVu Sans']
rcParams['mathtext.fontset'] = 'stix'
rcParams['axes.unicode_minus'] = False


def load_image(name, cropped):
    """读入照片；cropped=True 时按 CROP_BOX 做方形裁剪。"""
    img = Image.open(BASE / name).convert('RGB')
    if cropped:
        w, h = img.size
        box = (int(w * CROP_BOX[0]), int(h * CROP_BOX[1]),
               int(w * CROP_BOX[2]), int(h * CROP_BOX[3]))
        img = img.crop(box)
    return img


def grid_shape(n, cropped):
    """返回 (列数, 行数)。3 张用 2+1；5 张裁剪后改 2 列 × 3 行。"""
    if n <= 2:
        return n, 1
    if n in (3, 4):
        return 2, 2
    if n == 5:
        return (2, 3) if cropped else (3, 2)
    if n == 6:
        return 3, 2
    return 3, math.ceil(n / 3)


def choose_cell_width(n, cols, rows, aspect):
    """在可用宽度内尽量放大，同时保证整页高度放得下。"""
    max_w = (CONTENT_W - (cols - 1) * GAP_X) / cols
    cap_w = {1: 4.20, 2: 3.40, 3: 3.35, 4: 3.35}.get(n, max_w)
    w = min(max_w, cap_w)
    while True:
        img_h = w * aspect
        block_h = rows * (img_h + CAP_H) + (rows - 1) * GAP_Y
        if block_h <= CONTENT_H or w <= 1.2:
            return w
        w -= 0.02


def make_page(page, page_no, total_pages):
    fig = plt.figure(figsize=(A4_W, A4_H))
    fig.patch.set_facecolor('white')

    # 分类标题与分隔线
    fig.text(0.5, 1 - 0.50 / A4_H, page['heading'],
             ha='center', va='top', fontsize=15, fontweight='bold')
    fig.add_artist(Line2D([0.06, 0.94],
                          [1 - 0.82 / A4_H, 1 - 0.82 / A4_H],
                          transform=fig.transFigure, color='0.45', lw=0.8))

    items = page['figures']
    n = len(items)
    cropped = page.get('crop', False)
    sample = load_image(items[0][0], cropped)
    aspect = sample.height / sample.width
    cols, rows = grid_shape(n, cropped)
    w = choose_cell_width(n, cols, rows, aspect)
    img_h = w * aspect

    block_h = rows * (img_h + CAP_H) + (rows - 1) * GAP_Y
    # 顶部对齐：图紧接分类标题，余白留在页面下方
    y_bottom = max(CONTENT_BOTTOM, CONTENT_TOP - block_h - 0.10)
    cap_fs = 9.5 if cols >= 3 else 10.5

    for r in range(rows):
        row = items[r * cols:(r + 1) * cols]
        k = len(row)
        row_w = k * w + (k - 1) * GAP_X
        x0 = (A4_W - row_w) / 2
        row_top = y_bottom + block_h - r * (img_h + CAP_H + GAP_Y)

        for j, (name, caption) in enumerate(row):
            img = load_image(name, cropped)
            x = x0 + j * (w + GAP_X)
            y = row_top - img_h

            ax = fig.add_axes([x / A4_W, y / A4_H, w / A4_W, img_h / A4_H])
            ax.imshow(img, interpolation='lanczos')
            ax.set_axis_off()

            fig.text((x + w / 2) / A4_W, (y - 0.05) / A4_H, caption,
                     ha='center', va='top', fontsize=cap_fs)

    # 页码
    fig.text(0.5, 0.22 / A4_H, f'{page_no} / {total_pages}',
             ha='center', va='bottom', fontsize=9, color='0.40')
    return fig


def main():
    preview = '--preview' in sys.argv
    missing = [name for p in PAGES for name, _ in p['figures']
               if not (BASE / name).exists()]
    if missing:
        print('缺少图片：')
        for name in missing:
            print('  ', name)
        return 1

    with PdfPages(OUT_PDF) as pdf:
        meta = pdf.infodict()
        meta['Title'] = '傅里叶综合器组合实验 波形图集'
        meta['Subject'] = '示波器波形照片'

        for n, page in enumerate(PAGES, 1):
            fig = make_page(page, n, len(PAGES))
            pdf.savefig(fig, dpi=300)
            if preview:
                fig.savefig(BASE / f'preview_page{n}.png', dpi=120)
            plt.close(fig)

    count = sum(len(p['figures']) for p in PAGES)
    print(f'已生成 {OUT_PDF.name}（{len(PAGES)} 页，共 {count} 张图）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
