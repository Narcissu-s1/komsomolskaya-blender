"""按环线沿线顺序排出站台横幅图。使用本机 Arial，导出后工程只需嵌入的印刷图。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parents[1]/'assets'/'wayfinding'
out.mkdir(exist_ok=True)
stations=[
 ('Комсомольская','Komsomolskaya',[1]),
 ('Курская','Kurskaya',[3,10]),
 ('Таганская','Taganskaya',[7,8]),
 ('Павелецкая','Paveletskaya',[2]),
 ('Добрынинская','Dobryninskaya',[9]),
 ('Октябрьская','Oktyabrskaya',[6]),
 ('Парк культуры','Park Kultury',[1]),
 ('Киевская','Kievskaya',[3,4]),
 ('Краснопресненская','Krasnopresnenskaya',[7]),
 ('Белорусская','Belorusskaya',[2]),
 ('Новослободская','Novoslobodskaya',[9]),
 ('Проспект Мира','Prospekt Mira',[6])]
colors=['','#d53d32','#509b43','#016bb0','#27b9df','#805137','#f18422','#8b4793','#ffce00','#919697','#9ab742']
def font(sz,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('arialbd' if bold else 'arial')+'.ttf',sz)
for sense in [-1,1]:
    board=Image.new('RGB',(6144,474),'#e2e4e4')
    d=ImageDraw.Draw(board)
    d.rectangle((0,0,6143,473),outline='#454448',width=10)
    d.line((126,234,5950,234),fill=colors[5],width=19)
    d.polygon([(5945,199),(6044,234),(5945,269)],fill=colors[5])
    d.ellipse((53,168,185,300),fill=colors[5])
    d.text((119,230),'5',font=font(82,True),anchor='mm',fill='white')
    for i in range(12):
        ru,en,transfers=stations[i*sense]
        x=395+i*481
        d.ellipse((x-19,215,x+19,253),fill='#ffffff',outline=colors[5],width=8)
        d.text((x,130),ru,font=font(43 if len(ru)<17 else 39,True),anchor='mm',fill=('#a44231' if not i else '#111419'))
        d.text((x,181),en,font=font(30),anchor='mm',fill='#464a50')
        for j,v in enumerate(transfers):
            a=x+int((j-(len(transfers)-1)/2)*62)
            d.ellipse((a-25,281,a+25,331),fill=colors[v])
            d.text((a,304),str(v),font=font(31,True),anchor='mm',fill='white' if v!=8 else '#101010')
        if i==0:
            d.text((x,383),'Вы здесь  /  You are here',font=font(29,True),anchor='mm',fill='#9a3530')
    board.save(out/('Kurskaya.png' if sense==1 else 'Mira.png'))
