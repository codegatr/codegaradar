"""Render the native CODEGA mark and setup artwork at multiple resolutions."""
from PySide6.QtCore import Qt,QRectF,QPointF,QByteArray,QBuffer,QIODevice
from PySide6.QtGui import QImage,QPainter,QColor,QPen,QFont,QLinearGradient,QRadialGradient
from PySide6.QtWidgets import QApplication
import struct,math
from pathlib import Path
from terminal import Mark
app=QApplication([])
mark=Mark();mark.setAttribute(Qt.WA_NoSystemBackground)
def png(im):
    b=QByteArray();buf=QBuffer(b);buf.open(QIODevice.WriteOnly);im.save(buf,'PNG');return bytes(b)
def draw(n,tile):
    im=QImage(n,n,QImage.Format_ARGB32);im.fill(Qt.transparent)
    p=QPainter(im);p.setRenderHint(QPainter.Antialiasing);p.scale(n/48,n/48)
    if tile:
        p.setPen(Qt.NoPen);p.setBrush(QColor('#081523'));p.drawRoundedRect(QRectF(0,0,48,48),10,10)
    p.translate(2,2);mark.render(p,QPointF().toPoint());p.end()
    return im
sizes=[16,20,24,32,40,48,64,128,256]
entries=bytearray(struct.pack('<HHH',0,1,len(sizes)));blobs=bytearray()
for n in sizes:
    data=png(draw(n,True))
    entries+=struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(data),6+16*len(sizes)+len(blobs))
    blobs+=data
Path('codega.ico').write_bytes(entries+blobs)
draw(256,False).save('setup-small.png')
im=QImage(656,1256,QImage.Format_RGB32)
p=QPainter(im);p.scale(4,4);p.setRenderHint(QPainter.Antialiasing)
bg=QLinearGradient(0,0,164,314);bg.setColorAt(0,QColor('#0b2134'));bg.setColorAt(.5,QColor('#071425'));bg.setColorAt(1,QColor('#0e2134'));p.fillRect(QRectF(0,0,164,314),bg)
def text(y,s,size,c,spacing=1):
    f=QFont('Segoe UI');f.setPixelSize(size);f.setBold(True);f.setLetterSpacing(QFont.AbsoluteSpacing,spacing)
    p.setFont(f);p.setPen(QColor(c));p.drawText(QRectF(0,y,164,25),Qt.AlignCenter,s)
def pen(c,width=.5):p.setPen(QPen(QColor(c),width))
for k in range(1,23):
    pen('#142b40',.35);p.drawLine(k*14,0,k*14,314);p.drawLine(0,k*14,164,k*14)
p.save();p.translate(82,105);g=QRadialGradient(0,0,96);g.setColorAt(0,QColor('#194455'));g.setColorAt(1,QColor('#00164650'))
p.setPen(Qt.NoPen);p.setBrush(g);p.drawEllipse(QPointF(),96,96);p.setBrush(Qt.NoBrush)
for r in [46,56,70,87,106]:
    pen('#275067');p.drawEllipse(QPointF(),r,r)
for i in range(72):
    a=i*math.pi/36;u,v=math.cos(a),math.sin(a);r=66 if i%6 else 63
    pen('#508594',.65);p.drawLine(QPointF(u*r,v*r),QPointF(u*70,v*70))
for a,r,c in [(2.8,56,'#52efc1'),(5.3,70,'#80b6ff'),(4.2,87,'#52efc1'),(.55,56,'#52efc1'),(2,70,'#80b6ff')]:
    x,y=r*math.cos(a),r*math.sin(a);p.setPen(Qt.NoPen)
    for radius,col in [(5,'#25'+c[1:]),(1.8,c)]:
        p.setBrush(QColor(col));p.drawEllipse(QPointF(x,y),radius,radius)
p.drawImage(QRectF(-39,-39,78,78),draw(312,False));p.restore()
text(186,'CODEGA',21,'#f5fbff',2);text(206,'RADAR - BOT',12,'#52efc1',1.8)
pen('#335364');p.drawLine(43,246,121,246)
text(260,'BINANCE SPOT',8,'#9ebed1',1.4)
p.end();im.save('setup-side.png')

