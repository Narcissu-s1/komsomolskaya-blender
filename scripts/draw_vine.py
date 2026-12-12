"""重绘共青团站换乘上厅八角柱釉面砖，站在柱前观看，纵坐标向下。

在仓库根目录运行 python scripts/draw_vine.py，生成颜色和 16 位高度图。
"""
from pathlib import Path
import re

import cairo
import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "assets/transfer"
SCALE = 2.5
WIDTH, HEIGHT = 1000, 1225
H, W = 1152, 1024

relief = np.zeros((HEIGHT, WIDTH), 'float32')
ivory = np.zeros_like(relief)
svg = []


def draw(path, level, radius, mirrored=True, width=0, incised=False, aperture=False):
    surface = cairo.ImageSurface(cairo.FORMAT_A8, WIDTH, HEIGHT)
    pen = cairo.Context(surface)
    pen.scale(SCALE, SCALE)
    pen.set_source_rgba(1, 1, 1, 1)
    pen.set_line_cap(cairo.LINE_CAP_ROUND)
    pen.set_line_join(cairo.LINE_JOIN_ROUND)
    commands = re.findall(r"([MLCZ])([^MLCZ]*)", path)
    for flipped in range(1 + int(mirrored)):
        pen.save()
        if flipped:
            pen.translate(400, 0)
            pen.scale(-1, 1)
        for op, data in commands:
            values = [float(value) for value in data.split()]
            if op == "M":
                pen.move_to(*values)
            elif op == "L":
                pen.line_to(*values)
            elif op == "C":
                for step in range(0, len(values), 6):
                    pen.curve_to(*values[step:step+6])
            else:
                pen.close_path()
        if width:
            pen.set_line_width(width)
            pen.stroke()
        else:
            pen.fill()
        pen.restore()
        if not incised:
            style = 'fill="#711b1e"' if aperture else 'fill="#efe3c4"'
            if width:
                style = f'fill="none" stroke="#efe5c9" stroke-width="{width}" stroke-linecap="round"'
            flip = ' transform="translate(400 0) scale(-1 1)"' if flipped else ''
            svg.append(f'<path d="{path}" {style}{flip}/>')
    surface.flush()
    mask = np.frombuffer(surface.get_data(), dtype=np.uint8).reshape(HEIGHT, WIDTH)
    dist = cv2.distanceTransform((mask > 127).astype('uint8'), cv2.DIST_L2, 5)
    t = np.minimum(1, dist / (radius*SCALE))
    profile = np.sqrt(t*(2-t))
    if aperture:
        opening = mask.astype('float32')/255
        relief[:] *= 1-profile*.97
        ivory[:] *= 1-opening
    elif incised:
        relief[:] -= level*profile*ivory
    else:
        np.maximum(relief, level*profile, out=relief)
        np.maximum(ivory, mask/255, out=ivory)


# 柱棱串珠。两侧各保留半条，邻面相接后组成一条完整饰带。
draw("M-28 -5 L25 -5 L25 495 L-28 495 Z", .34, 10)
draw("M25 -5 L25 495", .49, 4, width=6)
draw("M-1 -5 L-1 495", .41, 4, width=6)
for j in range(10):
    y = j*49
    draw(f"M-3 {y+1} C9 {y+1} 22 {y+7} 20 {y+23} "
         f"19 {y+37} 8 {y+44} -3 {y+48} Z", .86, 23)
    draw(f"M-2 {y+11} C6 {y+11} 12 {y+17} 11 {y+23} "
         f"10 {y+30} 3 {y+34} -2 {y+34} Z", .95, 11)
    # 2016 年实拍图 187 可辨出上下交替的深色三角开口，卷心高度改为珠结。
    if j == 4:
        draw(f"M-2 {y-10} C28 {y-10} 38 {y+8} 37 {y+23} "
             f"35 {y+38} 17 {y+56} -2 {y+56} Z", .83, 25)
        draw(f"M-2 {y+2} C13 {y+2} 23 {y+8} 23 {y+23} "
             f"23 {y+36} 12 {y+43} -2 {y+43} Z", .97, 22)
    else:
        tip, base = (y+2, y+34) if j%2 else (y+32, y+1)
        draw(f"M-3 {base} L13 {base} C12 {(base+tip)/2} 4 {tip} -3 {tip} Z",
             1.0, 6, aperture=True)

# 上接一片花萼的束口及两枚外翻的嫩芽。
draw("M160 -8 L240 -8 C239 12 238 33 250 57 C239 57 232 52 227 46 "
     "C213 50 187 50 173 46 C168 52 161 57 150 57 C162 33 161 12 160 -8 Z", .63, 22, False)
draw("M155 11 C170 7 230 7 245 11 L244 20 C223 23 177 23 156 20 Z", .80, 7, False)
draw("M67 168 C84 123 120 83 118 54 C108 63 92 60 89 49 "
     "C79 24 110 4 129 13 C146 18 151 35 149 57 C161 47 163 34 167 19 "
     "L182 35 C176 48 170 60 162 66 C187 58 197 81 181 96 "
     "C177 88 168 89 163 96 C151 110 135 109 118 111 C97 122 79 151 67 168 Z", .67, 25)
draw("M86 129 C117 100 132 61 127 40 C148 68 104 114 86 129 Z", .84, 10)
draw("M104 40 C113 24 135 31 134 51 C126 36 118 36 104 40 Z", .81, 7)

# 外卷线从下部根茎一直卷入双心，实拍可见内侧留有两处酒红负形。
draw("M173 416 C170 373 134 347 100 322 C54 292 32 253 38 200 "
     "C43 146 77 116 119 119 C162 119 201 154 197 203 "
     "C196 243 164 269 127 263 C100 259 85 236 88 212 "
     "C91 192 103 181 115 180 C99 193 97 210 108 225 "
     "C118 241 140 244 154 232 C186 205 162 145 120 142 "
     "C86 140 62 167 57 205 C53 248 75 283 110 309 "
     "C147 338 170 359 184 390 Z", .68, 16)
draw("M46 210 C47 162 81 128 113 129 C157 129 190 166 185 207 C182 227 168 245 148 250",
     .80, 5, width=6.0)

# 环内三瓣叶片，叶尖向心，内折叶末端卷向中央的红色十字空隙。
draw("M42 195 C70 193 102 179 113 150 C117 155 119 166 119 171 "
     "C127 164 128 152 128 146 C148 155 148 179 137 197 "
     "C147 188 153 186 157 184 C172 207 147 239 135 249 "
     "C119 266 115 278 126 291 C127 277 140 272 152 277 "
     "C173 286 167 316 145 323 C116 331 91 305 86 281 "
     "C86 274 85 270 82 266 C78 272 77 279 78 287 "
     "C62 275 61 254 66 239 C58 242 52 249 49 257 "
     "C39 244 43 223 53 212 C45 211 37 214 33 217 C33 209 36 200 42 195 Z", .79, 27)
draw("M50 209 C85 204 110 182 121 164 C120 177 111 198 96 208 "
     "C79 218 61 216 50 209 Z", .92, 12)
draw("M88 235 C99 222 117 216 130 186 C128 213 109 239 108 262 "
     "C103 283 119 304 142 308 C112 315 89 289 88 260 Z", .92, 15)
draw("M130 301 C127 292 138 282 148 289 C158 299 149 313 140 312 "
     "C144 308 142 300 130 301 Z", .93, 10)

# 根部左右钩叶，中间扇叶与上下横缝处的束带。
draw("M162 463 C158 416 136 374 110 370 C96 368 82 383 89 401 "
     "C95 395 108 394 115 403 C131 425 101 448 74 435 "
     "C49 426 43 395 51 368 C47 365 40 365 36 367 "
     "C45 345 64 333 80 324 C85 319 86 313 82 309 "
     "C113 325 129 338 143 354 C156 370 177 394 186 421 L181 467 Z", .72, 24)
draw("M165 423 C139 371 108 342 81 363 C90 355 98 352 105 352 "
     "C92 343 80 346 67 352 C82 332 114 338 131 357 C149 378 162 406 165 423 Z", .87, 14)
draw("M87 423 C64 413 66 378 79 369 C71 397 81 414 102 413 "
     "C109 425 98 429 87 423 Z", .86, 11)
draw("M160 496 C164 456 152 428 144 398 C138 379 144 350 163 346 "
     "C174 344 180 348 182 354 C181 333 189 324 200 317 "
     "C211 324 219 333 218 354 C220 348 226 344 237 346 "
     "C256 350 262 379 256 398 C248 428 236 456 240 496 Z", .75, 33, False)
draw("M200 328 C178 354 194 396 200 454 C206 396 222 354 200 328 Z", .96, 16, False)
draw("M161 358 C181 359 183 393 187 427 C176 398 159 377 161 358 Z", .91, 11)
draw("M149 475 C152 466 155 454 161 448 L239 448 C245 454 248 466 251 475 "
     "C234 480 166 480 149 475 Z", .90, 16, False)
draw("M156 465 C176 462 224 462 244 465", .96, 4, False, 6)

# 卷叶内折槽单独处理，使高光可随视角移动，不在颜色上烘焙暗边。
for line in [
    "M105 104 C124 92 135 79 144 58",
    "M52 225 C71 215 94 211 111 196",
    "M69 256 C77 230 102 220 119 206",
    "M119 299 C99 277 114 250 127 229",
    "M58 355 C87 328 121 355 142 381",
    "M179 366 C182 395 186 411 190 435",
]:
    draw(line, .10, 2.2, width=3.2, incised=True)

# 有限的边缘釉厚、陶土起伏和乳浊度。首尾都以砖缝中心为边界。
rng = np.random.default_rng(1952)


def noise(nx, ny):
    field = rng.standard_normal((ny, nx), dtype=np.float32)
    x = np.arange(WIDTH, dtype='float32') * nx/WIDTH
    y = np.arange(HEIGHT, dtype='float32') * ny/HEIGHT
    return cv2.remap(field, *np.meshgrid(x, y), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)


x, y = np.meshgrid(np.arange(WIDTH, dtype='float32'), np.arange(HEIGHT, dtype='float32'))
x += .75*noise(31, 36) + .25*noise(85, 98)
y += .78*noise(31, 36) + .25*noise(85, 98)


def soften(src, blur):
    src = cv2.remap(src, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return cv2.GaussianBlur(src, (0, 0), blur)


mask = soften(ivory, 1.4)
raised = soften(relief, 2.3)
field = .65*noise(6, 7) + .25*noise(30, 35) + .10*noise(330, 390)
row = np.arange(HEIGHT) + .5
seam_dist = np.minimum(row, HEIGHT-row)[:, None] / SCALE
grout = np.clip((1.55-seam_dist)/.64, 0, 1).astype('float32')
bevel = np.clip((seam_dist-.7)/4.7, 0, 1).astype('float32')
bevel = np.sqrt(bevel*(2-bevel))
height = .19+.013*field+.003*noise(190, 232)+raised*.80
height = height*bevel+.067*(1-bevel)
red = np.array([113., 27., 30.], np.float32)
white = np.array([239., 227., 196.], np.float32)
rgb = red + (white-red)*mask[:, :, None]
rgb += (field*(4-1.4*mask) + .8*noise(146, 162))[:, :, None]
rgb += (np.array([134., 113., 93.]) - rgb)*grout[:, :, None]
color = cv2.resize(rgb, (W, H), interpolation=cv2.INTER_CUBIC)
depth = cv2.resize(height, (W, H), interpolation=cv2.INTER_CUBIC)
for array in (color, depth):
    array[0] = array[-1] = (array[0]+array[-1])*.5
    array[:, 0] = array[:, -1] = (array[:, 0]+array[:, -1])*.5
color = np.rint(np.clip(color, 0, 255)).astype('uint8')
Image.fromarray(color).save(OUT/"upper_vine.png")
Image.fromarray(np.rint(np.clip(depth, 0, 1)*65535).astype('uint16')).save(OUT/"upper_vine_height.png")
(ROOT/"work/upper_vine.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1152" viewBox="0 0 400 490" preserveAspectRatio="none">\n'
    '<rect width="400" height="490" fill="#711b1e"/>\n'+'\n'.join(svg)+'\n</svg>\n', encoding='utf-8')
