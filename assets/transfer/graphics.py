"""重绘站内灯箱、地贴及印在扶梯挡板上的图标。运行时只需要 Pillow。"""
from functools import lru_cache
from math import cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
INK = "#0b1420"
GREY = "#36414f"
BOARD = "#d5eefb"
CHEESE = "#ffce40"
RED = "#d62b3a"


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if bold else "segoeui.ttf"), size)


def label(draw, at, value, size, color=INK, bold=False, anchor="lm", limit=None):
    while limit and draw.textlength(value, font=font(size, bold)) > limit:
        size -= 1
    stroke = 1 if color in (INK, GREY) and size >= 40 else 0
    draw.text(at, value, font=font(size, bold), fill=color, anchor=anchor,
              stroke_width=stroke, stroke_fill=color)


def arrow(draw, cx, cy, size, angle=0, ink=INK):
    a = radians(angle)
    outline = [(-0.50, -0.089), (0.166, -0.089), (-0.11, -0.364),
               (0.02, -0.50), (0.519, 0), (0.02, 0.50),
               (-0.11, 0.364), (0.166, 0.089), (-0.5, 0.089)]
    draw.polygon([(cx + size * (x*cos(a)-y*sin(a)), cy + size * (y*cos(a)+x*sin(a)))
                  for x, y in outline], fill=ink)


def railway(draw, x, y, scale=1, color=INK, bg=BOARD):
    def xy(a, b):
        return (x+a*scale, y+b*scale)

    draw.rounded_rectangle([xy(-54, -52), xy(54, 38)], 16*scale, fill=color)
    draw.rounded_rectangle([xy(-17, -63), xy(17, -47)], 7*scale, outline=color, width=max(1, int(6*scale)))
    draw.rounded_rectangle([xy(-40, -35), xy(40, -4)], 4*scale, fill=bg)
    for n in (-1, 1):
        draw.ellipse([xy(n*32-6, 12), xy(n*32+6, 24)], fill=bg)
        draw.polygon([xy(n*32, 32), xy(n*53, 59), xy(n*33, 59), xy(n*15, 32)], fill=color)


def exit_tag(draw, x, y, value):
    draw.rectangle((x, y, x+193, y+110), fill=INK)
    label(draw, (x+96, y+49), value, 86, CHEESE, True, "mm")
    label(draw, (x+96, y+134), "Выходы", 35, GREY, False, "mm")


def diameter(draw, x, y):
    for i, (name, color, width) in enumerate([("D2", "#c22770", 128),
                                             ("D4", "#31a68e", 128),
                                             ("МЦД", "#ba1746", 181)]):
        draw.polygon([(x+36, y), (x+width, y), (x+width-36, y+85), (x, y+85)], fill=color)
        label(draw, (x+width/2, y+39), name, 54, "#ffffff", True, "mm")
        x += width-27


def station_disk(draw, x, y, number=1):
    draw.ellipse([x-62, y-62, x+62, y+62], fill=RED if number == 1 else "#885536")
    label(draw, (x, y-3), str(number), 94, "#ffffff", True, "mm")


def board_image():
    image = Image.new("RGB", (2400, 600), BOARD)
    return image, ImageDraw.Draw(image)


def north():
    image, d = board_image()
    label(d, (1760, 82), "Ленинградский и Ярославский вокзалы", 75, INK, True, "rm", 1690)
    label(d, (1760, 158), "Leningradsky, Yaroslavsky Vokzals", 49, GREY, False, "rm")
    railway(d, 1858, 107)
    exit_tag(d, 1960, 44, "1–2")
    arrow(d, 2263, 104, 124)
    label(d, (1760, 234), "Каланчёвская улица     Комсомольская площадь, 3", 54, INK, False, "rm")
    label(d, (1760, 296), "проспект Академика Сахарова     Краснопрудная улица", 54, INK, False, "rm")
    d.line((76, 350, 2324, 350), fill="#a6b2c4", width=4)
    label(d, (1710, 427), "Площадь трёх вокзалов", 77, INK, True, "rm")
    label(d, (1710, 514), "Ploshchad Tryokh Vokzalov", 52, GREY, False, "rm")
    diameter(d, 1765, 422)
    arrow(d, 2263, 463, 124)
    image.save(HERE / "north_exit.png")


def transfer(reverse=False):
    image, d = board_image()
    arrow(d, 119, 108, 131, 135 if reverse else 90)
    exit_tag(d, 232, 54, "3–4")
    railway(d, 516, 115)
    label(d, (618, 83), "Казанский вокзал", 82, INK, True)
    label(d, (620, 165), "Kazansky Vokzal", 48, GREY)
    label(d, (620, 237), "Комсомольская площадь, 2      Краснопрудная улица", 51)
    label(d, (620, 296), "Каланчёвская улица                    Рязанский проезд", 51)
    d.line((76, 352, 2324, 352), fill="#a6b2c4", width=4)
    arrow(d, 119, 462, 131, 135 if reverse else 90)
    station_disk(d, 310, 458)
    label(d, (429, 421), "Комсомольская", 76, INK, True)
    label(d, (429, 511), "Komsomolskaya", 47, GREY)
    label(d, (1753, 429), "Площадь трёх вокзалов", 58, INK, True, "rm", 602)
    label(d, (1753, 506), "Ploshchad Tryokh Vokzalov", 41, GREY, False, "rm", 602)
    diameter(d, 1783, 426)
    arrow(d, 2270, 466, 113, -45 if reverse else 180)
    image.save(HERE / ("transfer_back.png" if reverse else "transfer.png"))


def side(south, together=False):
    image, d = board_image()
    for row in range(2):
        left = south if together else (row == 0) == south
        y = 146 + row*284
        arrow(d, 116 if left else 2281, y, 127, 180 if left else 0)
        if row == 0:
            x = 238 if left else 1935
            exit_tag(d, x, y-80, "3–4")
            railway(d, 531 if left else 1850, y-23)
            label(d, (623 if left else 1750, y-59), "Казанский вокзал", 79, INK, True, "lm" if left else "rm")
            label(d, (625 if left else 1750, y+30), "Kazansky Vokzal", 51, GREY, False, "lm" if left else "rm")
            station_disk(d, 1535 if left else 820, y-11)
            label(d, (1640 if left else 710, y-59), "Комсомольская", 74, INK, True, "lm" if left else "rm", 661)
            label(d, (1640 if left else 710, y+29), "Komsomolskaya", 48, GREY, False, "lm" if left else "rm")
        else:
            x = 238 if left else 1935
            exit_tag(d, x, y-66, "1–2")
            label(d, (510 if left else 1840, y-49), "Ленинградский и Ярославский вокзалы", 69, INK, True, "lm" if left else "rm", 1322)
            label(d, (510 if left else 1840, y+45), "Leningradsky, Yaroslavsky Vokzals", 49, GREY, False, "lm" if left else "rm")
            diameter(d, 1900 if left else 74, y-38)
    d.line((76, 291, 2324, 291), fill="#a6b2c4", width=4)
    suffix = "_both" if together else ""
    image.save(HERE / (("side_left" if south else "side_right") + suffix + ".png"))


def line5():
    image, d = board_image()
    label(d, (1574, 245), "Комсомольская", 157, INK, True, "rm")
    label(d, (1574, 413), "Komsomolskaya", 83, GREY, False, "rm")
    d.ellipse((1678, 165, 1948, 435), fill="#885536")
    label(d, (1813, 282), "5", 201, "#ffffff", True, "mm")
    arrow(d, 2160, 300, 259)
    image.save(HERE / "line_5.png")
    image, d = board_image()
    label(d, (1792, 104), "Комсомольская", 89, INK, True, "rm")
    label(d, (1792, 198), "Komsomolskaya", 53, GREY, False, "rm")
    station_disk(d, 1930, 126, 5)
    arrow(d, 2160, 126, 147, 90)
    image.save(HERE / "north_back.png")


def ground():
    image = Image.new("RGBA", (3000, 492), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    color = "#e6d7b8"
    arrow(d, 190, 233, 253, -90, color)
    label(d, (793, 174), "Выход", 194, color, True, "mm")
    label(d, (793, 357), "Way out", 121, color, True, "mm")
    railway(d, 1637, 146, 1.8, color, (0, 0, 0, 0))
    label(d, (1637, 310), "Казанский", 82, color, True, "mm")
    label(d, (1637, 390), "вокзал", 82, color, True, "mm")
    label(d, (2511, 116), "1", 255, color, True, "mm")
    label(d, (2511, 303), "Комсомольская", 78, color, True, "mm")
    label(d, (2511, 390), "Komsomolskaya", 57, color, False, "mm")
    image.save(HERE / "ground.png")


def digital():
    image = Image.new("RGB", (900, 1600), "#064ac5")
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, 900, 675), fill="#bcd3ed")
    # 屏幕上方以建筑立面和蓝色门楣概括当日轮播广告。
    for i in range(15):
        x = i*76 - 177
        y0 = 88 - int((i-5)*11)
        d.polygon([(x, y0), (x+74, y0-11), (x+74, 680), (x, 680)], fill="#dbdeda")
        for j in range(3):
            y = y0+19+199*j
            d.polygon([(x+9, y), (x+59, y-9), (x+59, y+130), (x+9, y+136)], fill="#294053")
            d.line((x+33, y, x+33, y+130), fill="#acb8bd", width=5)
    d.polygon([(140, 325), (631, 221), (794, 280), (792, 689), (139, 689)], fill="#143252")
    d.polygon([(141, 311), (633, 206), (793, 275), (303, 370)], fill="#0467e5")
    d.rectangle((298, 363, 752, 677), fill="#5786aa")
    for j in range(4):
        d.rectangle((306+j*111, 367, 315+j*111, 678), fill="#13395b")
    d.rectangle((0, 675, 900, 1600), fill="#064ac5")
    label(d, (59, 814), "Заходите в", 114, "#ffffff", True)
    label(d, (59, 940), "самолет", 119, "#ffffff", True)
    d.rounded_rectangle((564, 893, 847, 1010), 11, fill="#ecf2ff")
    label(d, (706, 939), "плюс", 92, "#0651c7", True, "mm")
    label(d, (59, 1470), "samoletplus.ru", 70, "#ffffff", True)
    image.save(HERE / "display.png")


def caution():
    image = Image.new("RGB", (600, 816), "#e9e4d6")
    d = ImageDraw.Draw(image)
    for j in range(3):
        for k in range(2):
            x, y = (165+270*k, 142+264*j)
            color = "#153c75" if k == 0 else "#b92d25"
            figure = "#ffffff" if not k else "#20252a"
            d.ellipse((x-108, y-108, x+108, y+108), outline=color, width=13, fill=color if not k else "#ede8dc")
            d.ellipse((x-16, y-76, x+16, y-44), fill=figure)
            d.line((x, y-41, x+3, y+22, x-24, y+72), fill=figure, width=15)
            d.line((x, y-28, x-36, y+9), fill=figure, width=14)
            d.line((x, y-28, x+49, y-4), fill=figure, width=14)
            d.line((x+3, y+21, x+24, y+72), fill=figure, width=13)
            if j == 0:
                d.line((x+50, y-58, x+50, y+69), fill=figure, width=9)
            elif j == 1:
                d.rectangle((x+28, y+5, x+66, y+53), outline=figure, width=8)
            else:
                d.ellipse((x-63, y-16, x-39, y+8), fill=figure)
                d.line((x-51, y+12, x-51, y+66), fill=figure, width=12)
            if k:
                d.line((x-73, y-73, x+73, y+73), fill=color, width=15)
    image.save(HERE / "caution.png")


if __name__ == "__main__":
    north()
    transfer()
    transfer(True)
    side(False)
    side(True)
    side(False, True)
    side(True, True)
    line5()
    ground()
    digital()
    caution()
