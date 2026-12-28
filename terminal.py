import insights,continuity,lab,universe,wallet,opportunity
from PySide6.QtWidgets import QSystemTrayIcon,QMenu,QGridLayout
import pnl,csv
from PySide6.QtWidgets import QFileDialog
import core as C
import updater,uuid,re
from PySide6.QtWidgets import QProgressBar
import math,sys,time,json,os,queue,threading,webbrowser,traceback
from pathlib import Path
from PySide6.QtCore import QAbstractTableModel,QModelIndex,Qt,QPointF,QRectF,QTimer,QLockFile,QSize
from PySide6.QtGui import QConicalGradient,QPainter,QPen,QColor,QFont,QBrush,QLinearGradient,QRadialGradient,QPainterPath,QIcon,QPixmap,QPolygonF
from PySide6.QtWidgets import (QApplication,QWidget,QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QLineEdit,QComboBox,QTableView,QHeaderView,QAbstractItemView,QStackedWidget,QScrollArea,QCheckBox,QMessageBox,QSizePolicy,QToolTip)
BG='#080e19';P='#101a29';T='#eff6ff';SUB='#94aac4';LINE='#223248';A='#52efc1';R='#ff748d';G='#ffca74';B='#80b6ff'
def pen(c,w=1):return QPen(QColor(c),w)
def fnt(n,b=False):
    f=QFont('Segoe UI');f.setPixelSize(n);f.setBold(b);return f
def fmt(n):return '—' if n is None else f'{n:,.8f}'.rstrip('0').rstrip('.')
def pct(n):return '—' if n is None else f'{n:+.2f}%'
def color(n):return SUB if not n else A if n>0 else R
def label(txt='',size=13,col=T,bold=False):
    x=QLabel(txt);x.setFont(fnt(size,bold));x.setStyleSheet('color:'+col+';background:transparent;');x.setTextFormat(Qt.PlainText);return x
def btn(txt,fn,mode=''):
    b=QPushButton(txt);b.setObjectName(mode);b.clicked.connect(lambda:fn());b.setCursor(Qt.PointingHandCursor);b.setMinimumHeight(32);return b
def combo(items,chosen=None):
    c=QComboBox();c.addItems(items)
    if chosen in items:c.setCurrentText(chosen)
    return c
def box(parent,h=False,gap=8,m=0):
    l=(QHBoxLayout if h else QVBoxLayout)(parent);l.setSpacing(gap);l.setContentsMargins(m,m,m,m);return l
def row(l,*args,gap=8):
    q=box(None,True,gap)
    for x in args:
        if x is None:q.addStretch()
        else:q.addWidget(x)
    l.addLayout(q)
    return q
def card(l,stretch=0,pad=14):
    w=QFrame();w.setObjectName('panel');q=box(w,m=pad);l.addWidget(w,stretch);return q
class Rows(QAbstractTableModel):
    def __init__(self,headers,parent):
        super().__init__(parent)
        self.headers=headers
        self.rows=[]
        self.bold=fnt(12,True)
    def rowCount(self,parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)
    def columnCount(self,parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headers)
    def headerData(self,section,orientation,role=Qt.DisplayRole):
        if orientation==Qt.Horizontal and role==Qt.DisplayRole and 0<=section<len(self.headers):
            return self.headers[section]
    def data(self,index,role=Qt.DisplayRole):
        i,j=index.row(),index.column()
        if not index.isValid() or i>=len(self.rows) or j>=len(self.rows[i]):return
        cell=self.rows[i][j]
        text,tint=cell if isinstance(cell,tuple) else (cell,T)
        signal=j==1 and text=='İzle'
        if role==Qt.DisplayRole:return '●  İzle' if signal else text
        if role==Qt.ToolTipRole:return text
        if role==Qt.ForegroundRole:return QColor(tint)
        if role==Qt.FontRole and j==0:return self.bold
        if role==Qt.BackgroundRole and signal:return QColor('#12363a')
    def reset(self,records,headers=None):
        self.beginResetModel()
        if headers is not None:self.headers=headers
        self.rows=records
        self.endResetModel()

class DataGrid(QTableView):
    def rowCount(self):return self.model().rowCount()
    def columns(self,headers):
        if headers!=self.model().headers:self.model().reset([],headers)
    def symbol(self,row):return self.model().index(row,0).data()

def table(headers):
    t=DataGrid();t.setModel(Rows(headers,t))
    t.verticalHeader().hide();t.verticalHeader().setDefaultSectionSize(33)
    t.setShowGrid(False);t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows);t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);t.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
    t.horizontalHeader().setResizeContentsPrecision(32)
    t.setMinimumSize(20,40);t.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    return t

def fill(t,records):
    if records==t.model().rows:return
    old=t.currentIndex().row()
    sel=t.symbol(old) if old>=0 else None
    pos=t.verticalScrollBar().value()
    t.model().reset(records)
    if sel:
        for i,items in enumerate(records):
            if (items[0][0] if isinstance(items[0],tuple) else items[0])==sel:
                t.selectRow(i);break
    t.verticalScrollBar().setValue(pos)

class Mark(QWidget):
    def __init__(self):super().__init__();self.setFixedSize(44,44)
    def paintEvent(self,_):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(A),4,Qt.SolidLine,Qt.RoundCap))
        p.drawArc(QRectF(4,4,36,36),38*16,284*16)
        p.setPen(QPen(QColor(B),2,Qt.SolidLine,Qt.RoundCap))
        p.drawArc(QRectF(11,11,22,22),38*16,284*16)
        p.drawLine(QPointF(22,22),QPointF(40,14))
        p.setPen(Qt.NoPen);p.setBrush(QColor(A));p.drawEllipse(QPointF(22,22),4,4)
class Quote(QWidget):
    """Clickable 24-hour trace with hourly close samples."""
    def __init__(self,symbol,accent,choose):
        super().__init__();self.symbol=symbol;self.accent=accent;self.choose=choose
        self.points=[];self.tick=None;self.active=False
        self.setFixedHeight(66);self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(symbol+'  •  24 saatlik değişim ve saatlik kapanışlar  •  Grafiği aç')
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton:self.choose(self.symbol)
    def enterEvent(self,e):self.update()
    def leaveEvent(self,e):self.update()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        w=self.width();a=self.accent
        g=QLinearGradient(0,0,w*.8,60);g.setColorAt(0,QColor('#28'+a[1:]));g.setColorAt(1,QColor('#0f1b2b'))
        p.setBrush(g);p.setPen(pen(a if self.active or self.underMouse() else '#26394d'))
        p.drawRoundedRect(QRectF(.6,.6,w-1.2,64.8),11,11)
        p.setFont(fnt(12,True));p.setPen(pen(a));p.drawText(14,24,self.symbol[:-4])
        p.setPen(pen(SUB));p.setFont(fnt(10));p.drawText(46,24,'/ USDT')
        p.setFont(fnt(18,True));p.setPen(pen(T));p.drawText(14,49,fmt(self.tick[3]) if self.tick else '—')
        if not self.tick:return
        d=self.tick[10];c=color(d)
        p.setPen(pen(c));p.setFont(fnt(12,True));p.drawText(QRectF(w-90,7,77,22),Qt.AlignRight|Qt.AlignVCenter,pct(d))
        if len(self.points)<2:return
        v=self.points[:-1]+[self.tick[3]];lo=min(v);span=max(v)-lo or 1
        left=119;right=w-14
        path=QPainterPath()
        for i,price in enumerate(v):
            x=left+(right-left)*i/(len(v)-1);y=51-20*(price-lo)/span
            if i:path.lineTo(x,y)
            else:path.moveTo(x,y)
        p.setPen(pen(c,1.6));p.setBrush(Qt.NoBrush);p.drawPath(path)
        path.lineTo(right,62);path.lineTo(left,62);path.closeSubpath()
        fill=QLinearGradient(0,30,0,62);fill.setColorAt(0,QColor('#45'+c[1:]));fill.setColorAt(1,QColor('#00'+c[1:]))
        p.fillPath(path,fill);p.setBrush(QColor(c));p.drawEllipse(QPointF(right,y),2,2)

class Breadth(QWidget):
    def __init__(self):
        super().__init__();self.setFixedHeight(36);self.data=[]
        self.setToolTip('Güncel Spot paritelerinin 24 saatlik fiyat yönü')
    def paintEvent(self,e):
        p=QPainter(self);p.setFont(fnt(11,True));w=self.width()
        n=len(self.data);up=sum(x[10]>0 for x in self.data);down=sum(x[10]<0 for x in self.data)
        p.setPen(pen(A));p.drawText(0,14,'▲ '+str(up)+' yükselen')
        p.setPen(pen(SUB));p.drawText(QRectF(0,0,w,20),Qt.AlignCenter,'24 sa')
        p.setPen(pen(R));p.drawText(QRectF(0,0,w,20),Qt.AlignRight|Qt.AlignVCenter,str(down)+' düşen ▼')
        p.fillRect(0,24,w,4,QColor('#33485c'))
        if n:
            p.fillRect(0,24,round(w*up/n),4,QColor(A));p.fillRect(w-round(w*down/n),24,round(w*down/n),4,QColor(R))

class RangeLine(QWidget):
    def __init__(self):
        super().__init__();self.setFixedHeight(53);self.levels=None
        self.setToolTip('Daire son fiyatı, dikey çizgi alış limitini gösterir. Yerel plan seviyeleridir.')
    def paintEvent(self,e):
        if not self.levels:return
        stop,entry,target,px=self.levels
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);w=self.width()
        def pos(n):return 6+(w-12)*max(0,min(1,(n-stop)/(target-stop)))
        x=pos(entry);m=pos(px)
        p.setPen(pen(R,4));p.drawLine(QPointF(6,24),QPointF(x,24))
        p.setPen(pen(A,4));p.drawLine(QPointF(x,24),QPointF(w-6,24))
        p.setPen(pen(T,1.5));p.drawLine(QPointF(x,16),QPointF(x,32))
        p.setBrush(QColor(T));p.setPen(pen(BG,2));p.drawEllipse(QPointF(m,24),5.5,5.5)
        p.setFont(fnt(11,True));p.setPen(pen(SUB));p.drawText(QRectF(x-40,0,80,15),Qt.AlignCenter,'Alış limiti')
        p.setPen(pen(R));p.drawText(1,46,'Stop '+fmt(stop))
        p.setPen(pen(A));p.drawText(QRectF(0,33,w,18),Qt.AlignRight|Qt.AlignVCenter,'Hedef '+fmt(target))


class Orbit(QWidget):
    def mouseReleaseEvent(self,e):
        if e.button()!=Qt.LeftButton:return
        for rect,symbol in self.links:
            if rect.contains(e.position()):self.choose(symbol);break
    def mouseMoveEvent(self,e):
        self.setCursor(Qt.PointingHandCursor if any(r.contains(e.position()) for r,s in self.links) else Qt.ArrowCursor)
    def __init__(self,choose):
        super().__init__();self.data=[];self.choose=choose;self.links=[];self.setMouseTracking(True);self.setMinimumHeight(120);self.setMaximumHeight(190);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.setToolTip('Kutular en hızlı dört çiftin son ölçümdeki değişimini gösterir. Grafiğe geçmek için tıklayın. Merkeze yakınlık işlem hızını, renk fiyat yönünü gösterir.')
    def paintEvent(self,_):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        w,h=self.width(),self.height();r=min(h*.47,w*.29);origin=QPointF(w*.5,h*.5)
        p.translate(origin);rad=QRadialGradient(0,0,r);rad.setColorAt(0,QColor('#164957'));rad.setColorAt(1,QColor(P))
        p.setPen(Qt.NoPen);p.setBrush(rad);p.drawEllipse(QPointF(),r,r)
        p.setBrush(Qt.NoBrush);p.setPen(pen('#244254'))
        for a in [.46,.66,.84,1]:p.drawEllipse(QPointF(),a*r,a*r)
        for k in range(12):
            a=k*math.pi/6;p.drawLine(QPointF(.46*r*math.cos(a),.46*r*math.sin(a)),QPointF(r*math.cos(a),r*math.sin(a)))
        gradient=QConicalGradient(0,0,45)
        gradient.setColorAt(0,QColor('#6052efc1'));gradient.setColorAt(.23,QColor('#0052efc1'));gradient.setColorAt(1,QColor('#0052efc1'))
        p.setBrush(gradient);p.setPen(Qt.NoPen);p.drawEllipse(QPointF(),r,r)
        p.setBrush(QColor(P));p.drawEllipse(QPointF(),r*.43,r*.43)
        for tick in range(60):
            angle=tick*math.pi/30
            p.setPen(pen('#49838b' if tick%5==0 else '#244458'))
            p.drawLine(QPointF(math.sin(angle)*r*.95,math.cos(angle)*r*.95),QPointF(math.sin(angle)*r,math.cos(angle)*r))
        dots=sorted((x for x in self.data if x[5]),key=lambda x:-x[5])[:68]
        p.setPen(Qt.NoPen)
        for i,x in enumerate(dots):
            a=i*2.39996-.55;d=(.5+.48*i/68)*r;c=color(x[4]);pt=QPointF(math.cos(a)*d,math.sin(a)*d)
            p.setBrush(QColor('#25'+c[1:]));p.drawEllipse(pt,6,6);p.setBrush(QColor(c));p.drawEllipse(pt,2.6,2.6)
        num=sum(x[2] in ('Yukarı','Aşağı','Yoğun') for x in self.data)
        p.setPen(pen(T));p.setFont(fnt(22,True));p.drawText(QRectF(-36,-22,72,29),Qt.AlignCenter,str(num) if dots else '—')
        p.setPen(pen(SUB));p.setFont(fnt(10));p.drawText(QRectF(-37,4,74,19),Qt.AlignCenter,'HAREKET')
        self.links=[]
        for i,x in enumerate(dots[:4]):
            side=-1 if i%2==0 else 1;y=(-1 if i<2 else 1)*r*.62
            col=color(x[4]);width=w*.5-r-5
            bounds=QRectF(-w*.5 if side<0 else r+5,y-18,width,36)
            self.links.append((bounds.translated(origin),x[0]))
            p.setBrush(QColor('#131f30'));p.setPen(pen('#22354a'));p.drawRoundedRect(bounds.adjusted(1,0,-1,0),7,7)
            p.setPen(pen(T));p.setFont(fnt(10,True))
            p.drawText(bounds.adjusted(2,0,-2,-15),Qt.AlignCenter,p.fontMetrics().elidedText(x[0],Qt.ElideRight,int(width-8)))
            p.setPen(pen(col));p.setFont(fnt(10))
            p.drawText(bounds.adjusted(0,14,0,0),Qt.AlignCenter,pct(x[4]))
class Chart(QWidget):
    def __init__(self):
        super().__init__();self.setMinimumHeight(138);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.levels=None;self.bars=[];self.n=65;self.mouse=None;self.setMouseTracking(True);self.ema=True;self.volume=True;self.msg='Mumlar yükleniyor…'
    def wheelEvent(self,e):
        self.n=max(20,min(108,self.n+(-6 if e.angleDelta().y()>0 else 6)));self.update()
    def mouseMoveEvent(self,e):self.mouse=e.position();self.update()
    def leaveEvent(self,e):self.mouse=None;self.update()
    def paintEvent(self,_):
        p=QPainter(self);p.setFont(fnt(11));p.setPen(pen(SUB))
        if not self.bars:p.drawText(self.rect(),Qt.AlignCenter,self.msg);return
        bars=self.bars[-self.n:];n=len(bars);w=self.width()-80;h=self.height()-23;top=26
        low=min(float(b[3]) for b in bars);high=max(float(b[2]) for b in bars);rng=max(1e-12,high-low)
        if self.levels:low=min(low,self.levels[0]);high=max(high,self.levels[2])
        rng=max(rng,high-low);low-=rng*.07;high+=rng*.07
        bottom=h*.8 if self.volume else h
        def y(v):return top+(high-float(v))*(bottom-top)/(high-low)
        def x(i):return (i+.5)*w/n
        def line(a,b,c,d):p.drawLine(QPointF(a,b),QPointF(c,d))
        for j in range(5):
            v=low+j*(high-low)/4;p.setPen(pen(LINE));line(0,y(v),w,y(v));p.setPen(pen(SUB));p.drawText(QPointF(w+6,y(v)+4),fmt(v)[:11])
            i=round((n-1)*j/4);p.setPen(pen(LINE));line(x(i),top,x(i),h);p.setPen(pen(SUB));p.drawText(QPointF(max(0,x(i)-16),h+17),time.strftime('%H:%M' if bars[i][6]-bars[i][0]<3600000 else '%d/%m',time.localtime(bars[i][0]/1000)))
        if self.levels:
            stop,base,target=self.levels
            for a,b,c in [(target,base,A),(base,stop,R)]:
                p.fillRect(QRectF(0,y(a),w,y(b)-y(a)),QColor('#0c'+c[1:]))
            for point,c in zip(self.levels,(R,B,A)):
                q=pen(c);q.setStyle(Qt.DashLine);p.setPen(q);line(0,y(point),w,y(point))
        peak=max(float(b[7]) for b in bars) or 1;cw=max(1,w/n*.66)
        for i,b in enumerate(bars):
            o,hi,lo,c=map(float,b[1:5]);col=A if c>=o else R;p.setPen(pen(col))
            line(x(i),y(hi),x(i),y(lo));p.fillRect(QRectF(x(i)-cw/2,min(y(o),y(c)),cw,max(abs(y(o)-y(c)),1)),QColor(col))
            if self.volume:
                v=h*.16*float(b[7])/peak;p.fillRect(QRectF(x(i)-cw/2,h-v,cw,v),QColor('#75'+col[1:]))
        if self.ema:
            p.save();p.setClipRect(QRectF(0,top,w,bottom-top));p.setRenderHint(QPainter.Antialiasing)
            for length,col in [(9,G),(21,B)]:
                last=float(self.bars[0][4]);path=QPainterPath()
                for i,b in enumerate(self.bars):
                    last+=(float(b[4])-last)*2/(length+1);k=i-len(self.bars)+n
                    if k<0:continue
                    if k==0:path.moveTo(x(k),y(last))
                    else:path.lineTo(x(k),y(last))
                p.setPen(pen(col,1.4));p.drawPath(path)
            p.restore()
        v=float(bars[-1][4]);col=A if v>=float(bars[-1][1]) else R
        q=pen(col);q.setStyle(Qt.DashLine);p.setPen(q);line(0,y(v),w,y(v));p.fillRect(QRectF(w,y(v)-9,80,18),QColor(col));p.setPen(pen(BG));p.drawText(QPointF(w+5,y(v)+4),fmt(v))
        if self.levels:
            previous=top-16
            for price,c,title in zip(reversed(self.levels),(A,B,R),('HEDEF','LİMİT','STOP')):
                cy=max(previous+17,y(price));previous=cy
                p.setFont(fnt(10,True));p.setPen(pen(c));p.setBrush(QColor('#101f30'))
                p.drawRoundedRect(QRectF(1,cy-8,115,16),4,4)
                p.drawText(QPointF(6,cy+3.5),title+'   '+fmt(price))
            p.setFont(fnt(11))
        i=n-1
        if self.mouse and self.mouse.x()<w:
            i=min(n-1,max(0,int(self.mouse.x()*n/w)));p.setPen(pen(SUB));line(x(i),top,x(i),h);line(0,self.mouse.y(),w,self.mouse.y())
        b=bars[i];p.setPen(pen(SUB));p.drawText(QPointF(2,14),time.strftime('%d/%m %H:%M',time.localtime(b[0]/1000))+'     '+'    '.join(a+' '+fmt(float(v)) for a,v in zip(['A','Y','D','K'],b[1:5])))

QSS="""
QWidget{color:#eef4ff;background:transparent}
QWidget#base{background:#080e19}
QFrame#panel{background:#101a29;border:1px solid #223248;border-radius:14px}
QPushButton,QComboBox,QLineEdit{border:1px solid #2a3d55;border-radius:7px;padding:6px 9px;background:#162338}
QPushButton{font-weight:600} QPushButton:hover,QComboBox:hover{background:#243852;border-color:#5486aa}
QPushButton#main{background:#52efc1;color:#051d1c;border:none;font-weight:bold}
QPushButton#stop{color:#ff8797;background:#361f2b;border-color:#683343}
QPushButton:disabled,QPushButton#main:disabled{background:#1c2b3b;color:#8999ac}
QLineEdit:focus{border:1px solid #52efc1}
QComboBox QAbstractItemView{background:#18283e;color:#eff6ff;selection-background-color:#275472;selection-color:white;padding:4px}
QComboBox:disabled{color:#c2d1e3;background:#132235}
QTableView{border:0;background:#101a29;selection-background-color:#1c3a46;selection-color:#efffff;outline:0}
QTableView::item{border-bottom:1px solid #1b2a3e;padding:0 3px}
QTableView::item:hover{background:#1b3247}
QPushButton#main:hover{background:#86ffdc}
QHeaderView::section{padding:6px 2px;color:#94aac4;background:#142134;border:0;font-weight:600}
QScrollBar:vertical{background:#122035;width:10px}
QScrollBar::handle:vertical{background:#6489a9;min-height:34px;border-radius:5px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QScrollArea{border:0}QCheckBox{padding:3px 0}
QToolTip{color:#eef4ff;background:#17283a;border:1px solid #405770}
"""
def progress(a):
    total=C.D(a['origQty']);done=C.D(a['executedQty'])
    def display(x):
        t=format(x,'f')
        return t.rstrip('0').rstrip('.') if '.' in t else t
    return (float(min(100,max(0,done*100/total))) if total>0 else None,display(total) if total else '—',display(done),display(max(total-done,0)) if total else '—')

class NetChart(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(88)
        self.values=[]
        self.setToolTip('Her satış gerçekleşmesinden sonra dönem başından itibaren biriken net sonuç. Yatay eksen işlem sırasıdır.')
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(),QColor(P))
        p.setFont(fnt(12,True));p.setPen(QColor(SUB))
        p.drawText(12,24,'Birikimli net K/Z')
        p.drawText(12,45,'USDT  /  Satış sırası')
        if len(self.values)<2:
            p.drawText(190,45,'Bu dönemde satış yok.')
            return
        low,high=min(self.values),max(self.values)
        span=float(high-low) or 1
        def y(v):return 12+float(high-v)*62/span
        right=self.width()-100
        p.setPen(pen(LINE,1));p.drawLine(QPointF(165,y(0)),QPointF(right,y(0)))
        pts=[QPointF(165+i*(right-165)/(len(self.values)-1),y(v)) for i,v in enumerate(self.values)]
        for i in range(1,len(pts)):
            p.setPen(pen(A if self.values[i]>=self.values[i-1] else R,2))
            p.drawLine(pts[i-1],pts[i])
        for pt,v in zip(pts,self.values):
            p.setPen(Qt.NoPen);p.setBrush(QColor(color(v)));p.drawEllipse(pt,3,3)
        p.setPen(QColor(color(self.values[-1])))
        p.drawText(right+10,int(pts[-1].y())+5,f'{self.values[-1]:+.5f}')

class ProfitReport(QWidget):
    def __init__(self,parent=None,hidden=False):
        super().__init__(parent,Qt.Window)
        self.setObjectName('base');self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(updater.BRAND+'   /   İşlem geçmişi')
        self.resize(1160,736);self.setMinimumSize(960,590)
        self.q=queue.Queue();self.data=None;self.loading=False
        root=box(self,m=20,gap=13)
        self.mask=QCheckBox('Tutarları gizle');self.mask.setChecked(hidden)
        self.mask.toggled.connect(self.render)
        self.export=btn('CSV kaydet',self.save);self.export.setEnabled(False)
        self.reload=btn('Yenile',self.fetch,'main')
        row(root,Mark(),label('CODEGA',18,T,True),label('RADAR - BOT',18,A,True),None,self.mask,self.export,self.reload)
        self.range=combo(['Son 24 saat','Son 7 gün','Son 30 gün','Tüm geçmiş'],'Tüm geçmiş')
        self.range.setMinimumWidth(160)
        self.days=None
        self.range.currentIndexChanged.connect(self.change_range)
        row(root,label('İşlem geçmişi',22,T,True),label(' /   Bot işlemleri   •   Spot   •   USDT',13,SUB),None,self.range)
        self.period=label('Binance işlem geçmişi sorgulanıyor…',13,SUB)
        root.addWidget(self.period)
        grid=box(None,True,10);root.addLayout(grid)
        self.metrics=[]
        for title,col in [('Gerçekleşen net',T),('Kâr',A),('Zarar',R),('Komisyon ≈',G),('Açık K/Z ≈',B)]:
            c=card(grid,1,13);c.addWidget(label(title,13,SUB,True))
            v=label('—',21,col,True);c.addWidget(v);self.metrics.append(v)
        self.curve=NetChart();root.addWidget(self.curve)
        section=card(root,1,15)
        self.counts=label('',12,SUB)
        row(section,label('İşlem grupları',16,T,True),None,self.counts)
        self.headers=['Son işlem','Parite','Durum','Alış tutarı','Net satış','Ücret ≈','Net K/Z','Açık K/Z ≈']
        self.tbl=table(self.headers);self.tbl.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents);section.addWidget(self.tbl,1)
        self.status=label('',13,G);self.status.setWordWrap(True);root.addWidget(self.status)
        note=label('Net sonuç, satılan miktarın komisyon dahil maliyetine göre hesaplanır. Ücretleri tekrar düşmeyin. Açık K/Z, cüzdanda doğrulanan satış emri miktarının son fiyatla tahminidir. Gelecek satış komisyonu hariçtir. Manuel işlemler ve diğer hesap hareketleri kapsam dışıdır.',12,SUB)
        note.setWordWrap(True);root.addWidget(note)
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll);self.timer.start(250)
        self.auto=QTimer(self);self.auto.timeout.connect(self.fetch);self.auto.start(60000)
    def showEvent(self,e):
        super().showEvent(e)
        if not self.data:self.fetch()
    def change_range(self,index):
        self.days=(1,7,30,None)[index]
        self.data=None;self.render();self.fetch()
    def start_label(self,end):
        return pnl.stamp(pnl.window_start(end,self.days)) if self.days else 'İlk yerel kayıt'
    def fetch(self):
        if self.loading or not self.isVisible():return
        days=self.days
        self.range.setEnabled(False)
        if self.data is None:self.period.setText('Binance işlemleri doğrulanıyor…')
        self.loading=True;self.reload.setEnabled(False);self.reload.setText('Alınıyor…')
        def run():
            try:self.q.put(pnl.report(days=days))
            except Exception:self.q.put(None)
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        if self.q.empty():return
        self.range.setEnabled(True);self.data=self.q.get();self.loading=False;self.reload.setEnabled(True);self.reload.setText('Yenile');self.render()
    def render(self,*_):
        hide=self.mask.isChecked()
        self.export.setEnabled(bool(self.data) and not hide)
        self.curve.setVisible(bool(self.data) and not hide)
        self.curve.values=pnl.realized_path(self.data[1]) if self.data and not hide else []
        self.curve.update()
        if not self.data:
            for v in self.metrics:v.setText('—')
            fill(self.tbl,[]);self.counts.clear();self.period.setText('Veri alınamadı • Bağlantıyı kontrol edip yenileyin.');self.status.clear();return
        end,rows,warnings=self.data
        self.period.setText(self.start_label(end)+'    →    '+pnl.stamp(end)+'    TSİ     •     60 sn arayla yenilenir')
        wins=[r['net'] for r in rows if r['net']>0];losses=[r['net'] for r in rows if r['net']<0]
        marks=[r['mark'] for r in rows if r['active']]
        self.counts.setText(f'{len(wins)} kârlı   /   {len(losses)} zararlı   /   {len(marks)} açık')
        net=sum(wins)+sum(losses)
        self.metrics[0].setStyleSheet('color:'+color(net))
        def amount(v):
            if v is None:return '—'
            return '••••' if hide else f'{v:.5f}'
        for widget,n in zip(self.metrics,[net,sum(wins),sum(losses),sum(r['fees'] for r in rows),sum(marks) if marks and None not in marks else None]):
            widget.setText(amount(n) if rows else '—')
        records=[]
        for r in rows:
            def result(n):return (amount(n),SUB if hide else color(n))
            records.append([pnl.stamp(r['time']) if r['time'] else 'Önceki',r['symbol'],('Açık',B) if r['active'] else ('Kapalı',SUB),amount(r['spent']),amount(r['received']),amount(r['fees']),result(r['net'] if r['sold'] else None),result(r['mark'])])
        fill(self.tbl,records)
        self.status.setText(('Kısmi rapor • Yalnızca doğrulananlar dahil. '+' '.join(dict.fromkeys(warnings))) if warnings else ('Bu dönemde kayıtlı bot işlemi bulunamadı.' if not rows else 'Binance gerçekleşmeleri   •   Açık tahmin, gerçekleşen nete eklenmez.'))
    def save(self):
        if not self.data or self.mask.isChecked():return
        end,rows,warnings=self.data
        path,_=QFileDialog.getSaveFileName(self,'Raporu kaydet','CODEGA-'+str(self.days or 'tum')+'-'+str(end)+'.csv','CSV (*.csv)')
        if not path:return
        try:
            with open(path,'w',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f,delimiter=';')
                writer.writerow(['Başlangıç TSİ','Bitiş TSİ','Kapsam',*self.headers,'Satılan adet','Grup bakiyesi'])
                for r in rows:
                    def num(v):return '' if v is None else format(v,'.10f').replace('.',',')
                    writer.writerow([self.start_label(end),pnl.stamp(end),'Kısmi' if warnings else 'Bot Spot USDT',pnl.stamp(r['time']) if r['time'] else '',r['symbol'],'Açık' if r['active'] else 'Kapalı',*[num(r[k]) for k in ('spent','received','fees','net','mark','sold','qty')]])
        except OSError:QMessageBox.warning(self,'CSV','Dosya kaydedilemedi.')


class Ladder(QWidget):
    def __init__(self):
        super().__init__();self.book=None;self.setFixedHeight(129)
        self.setToolTip('En iyi beş kademede fiyat ve baz varlık miktarı. Çubuklar gösterilen en büyük miktara göre ölçeklenir.')
    def paintEvent(self,e):
        p=QPainter(self);w=self.width()
        p.setFont(fnt(11,True))
        if not self.book:
            p.setPen(pen(SUB));p.drawText(self.rect(),Qt.AlignCenter,'Kademe verisi bekleniyor');return
        _,bids,asks=self.book
        largest=max(q for side in (bids,asks) for _,q in side[:5])
        half=(w-8)/2
        for j,(side,name,c) in enumerate(((bids,'ALIŞ',A),(asks,'SATIŞ',R))):
            left=j*(half+8)
            p.setPen(pen(c));p.drawText(QPointF(left+4,13),name)
            p.setPen(pen(SUB));p.drawText(QRectF(left,0,half-4,18),Qt.AlignRight|Qt.AlignVCenter,'Adet')
            for i,(price,qty) in enumerate(side[:5]):
                y=20+i*22;width=half*float(qty/largest)
                p.fillRect(QRectF(left,y,half,20),QColor('#0c1828'))
                p.fillRect(QRectF(left+(half-width if not j else 0),y,width,20),QColor('#35'+c[1:]))
                p.setFont(fnt(11 if half>135 else 10))
                def compact(x):
                    for scale,suffix in [(10**9,'B'),(10**6,'M'),(1000,'K')]:
                        if x>=scale:return f'{x/scale:.1f}'+suffix
                    return f'{float(x):.4g}'
                p.setPen(pen(c));p.drawText(QPointF(left+4,y+14),fmt(price))
                p.setPen(pen(T));p.drawText(QRectF(left+half*.58,y,half*.42-4,20),Qt.AlignRight|Qt.AlignVCenter,compact(qty))

class Insights(QWidget):
    def __init__(self):
        super().__init__();layout=box(self,gap=9)
        self.sample=None;self.pool=None;self.spread=None;self.stamp=0
        self.symbol='';self.amount='';self.hidden=False
        self.title=label('Emir defteri',14,T,True);self.clock=label('—',11,SUB)
        row(layout,self.title,None,self.clock)
        self.ladder=Ladder();layout.addWidget(self.ladder)
        self.ratio=QProgressBar();self.ratio.setFixedHeight(5);self.ratio.setRange(0,1000);self.ratio.setTextVisible(False)
        self.ratio.setStyleSheet('QProgressBar{background:#fd788e;border:0;border-radius:2px}QProgressBar::chunk{background:#52efc1;border-radius:2px}')
        self.ratio.setToolTip('İlk beş kademedeki toplam adet payı. Yön tahmini değildir.')
        layout.addWidget(self.ratio)
        self.left=label('',11,A,True);self.right=label('',11,R,True);self.mid=label('',11,T)
        row(layout,self.left,None,self.mid,None,self.right)
        self.estimate=label('',11,B);self.estimate.setWordWrap(True);layout.addWidget(self.estimate)
        self.estimate.setToolTip('İlk 20 satış kademesinden hesaplanan teorik ortalama. Fiyat farkı en iyi satışa göredir. Komisyon ve miktar yuvarlaması hariçtir.')
        section=card(layout,0,10)
        section.parentWidget().setStyleSheet('QFrame#panel{background:#101f31;border:1px solid #253b53;border-radius:10px}')
        layout=section
        self.count=label('',12,B,True)
        row(layout,label('Giriş koşulları',14,T,True),None,self.count)
        self.lines=[]
        for i in range(5):
            key=label('',12,SUB);value=label('',12,T,True);row(layout,key,None,value);self.lines.append((key,value))
        self.note=label('',11,SUB);self.note.setWordWrap(True);layout.addWidget(self.note)
    def clear(self,symbol):
        self.symbol=symbol;self.title.setText(symbol+'  /  Derinlik')
        self.sample=None;self.setbook(None)
    def setbook(self,book):
        self.ladder.book=book;self.ladder.update()
        self.stamp=time.monotonic() if book else 0
        self.ratio.setVisible(bool(book))
        if book:
            _,bids,asks=book
            self.clock.setText(time.strftime('%H:%M:%S'))
            self.spread=100*(asks[0][0]/bids[0][0]-1)
            a,b=[sum(q for _,q in levels[:5]) for levels in (bids,asks)]
            share=round(100*a/(a+b),1)
            self.ratio.setValue(int(10*share))
            self.left.setText(f'Alış %{share:.1f}');self.right.setText(f'Satış %{100-share:.1f}')
            self.mid.setText('Makas '+insights.percent(self.spread))
        else:
            self.spread=None;self.clock.setText('—');self.left.clear();self.right.clear();self.mid.clear()
        self.render_data()
    def render_data(self):
        book=self.ladder.book
        msg=''
        if book and self.symbol.endswith('USDT') and self.amount and not self.hidden:
            impact=insights.impact(book[2],self.amount)
            msg=(self.amount+' USDT için ort. fiyat '+fmt(impact[0])+'   •   Fark '+insights.percent(impact[1])) if impact else 'İlk 20 kademede yeterli miktar yok.'
        self.estimate.setText(msg);self.estimate.setVisible(bool(msg))
        valid=self.sample and 0<=time.time()-self.sample[1]/1000<900
        metrics=insights.checks(self.sample,self.spread) if valid else []
        self.count.setText(f'{sum(x[2] is True for x in metrics)} / 5' if metrics and self.spread is not None else '—')
        for i,(key,value) in enumerate(self.lines):
            key.setVisible(bool(metrics));value.setVisible(bool(metrics))
            if metrics:
                title,text,ok=metrics[i];key.setText(title);value.setText(text+('  ✓' if ok else ''))
                value.setStyleSheet('color:'+(A if ok else G if ok is False else SUB))
        if not valid:note='Kapanmış 15 dk verisi bekleniyor.'
        elif not self.symbol.endswith('USDT'):note='Yalnızca izleme • Strateji USDT çiftleriyle çalışır.'
        elif self.pool is None:note='Strateji listesi bekleniyor.'
        elif self.symbol not in self.pool:note='Tarama listesi dışında • Bu turda giriş yok.'
        elif self.spread is None:note='Makas doğrulanamadı.'
        elif all(x[2] for x in metrics):note='Ön koşullar sağlandı. Bakiye ve emir kontrolleri ayrıca uygulanır.'
        else:note='Bekliyor • İşaretlenmeyen koşullar sağlanmadı.'
        self.note.setText('15 dk   •   '+note)


class FillAlerts:
    def __init__(self,owner,path):
        self.owner=owner
        self.path=path
        self.pending=[]
        self.popup=None
        self.timer=QTimer(owner)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.advance)
        try:self.seen=path.read_text('ascii').splitlines()[-256:]
        except (OSError,UnicodeError):self.seen=[]

    def receive(self,order):
        if order.get('status')!='FILLED' or order.get('side') not in ('BUY','SELL'):return
        uid=C.hashlib.sha256(f"{order['symbol']}/{order['orderId']}".encode()).hexdigest()
        if uid in self.seen:return
        self.seen=(self.seen+[uid])[-256:]
        try:
            tmp=self.path.with_suffix('.tmp')
            tmp.write_text('\n'.join(self.seen),'ascii')
            tmp.replace(self.path)
        except OSError:pass
        if self.owner.cfg.get('alerts',True):
            self.pending.append(order)
            if self.popup is None:self.advance()

    def clear(self):
        self.pending.clear()
        self.advance()

    def advance(self):
        self.timer.stop()
        if self.popup is not None:
            self.popup.close()
            self.popup.deleteLater()
            self.popup=None
        if not self.pending:return
        while self.pending and self.pending[0].get('nearStop') and time.time()*1000-self.pending[0]['updateTime']>15000:
            self.pending.pop(0)
        if not self.pending:return
        order=self.pending.pop(0)
        warning=order.get('nearStop',False)
        buy=order.get('side')=='BUY'
        accent=A if buy else B
        title='Alım gerçekleşti' if buy else 'Satış gerçekleşti'
        if warning:
            accent=R
            title='Stop seviyesi görüldü' if order['gap']<=0 else 'Satış stopu yakın'
        if order.get('demo'):title='Örnek bildirim • Gerçek işlem yok'
        w=self.popup=QFrame(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus)
        w.setAttribute(Qt.WA_ShowWithoutActivating)
        w.setAttribute(Qt.WA_QuitOnClose,False)
        w.setObjectName('fillAlert')
        w.setStyleSheet(f'#fillAlert {{background:{P};border:1px solid {LINE};border-left:4px solid {accent}}}')
        box=QVBoxLayout(w)
        box.setContentsMargins(16,10,12,16)
        row(box,label('CODEGA  /  RADAR',12,accent,True),None,btn('×',self.advance))
        if order.get('updateTime'):
            title+='   •   '+time.strftime('%H:%M:%S',time.localtime(order['updateTime']/1000))
        box.addWidget(label(title,16,T,True))
        text=order['symbol']
        if warning:
            if order.get('more'):text+=f" ve {order['more']} emir daha"
            text+=f"   •   Fark %{order['gap']:.3f}   •   Emirleri kontrol edin"
        elif not self.owner.cfg.get('hide'):
            text+=f"   •   {order['executedQty']} adet   •   {order.get('cummulativeQuoteQty','—')} USDT"
        box.addWidget(label(text,13,SUB))
        w.setMinimumWidth(342)
        w.adjustSize()
        area=self.owner.screen().availableGeometry()
        w.move(area.right()-w.width()-18,area.bottom()-w.height()-18)
        w.show()
        self.timer.start(8000)

    def preview(self):
        self.pending.append(dict(demo=True,side='BUY',symbol='BTCUSDT',executedQty='0.001',cummulativeQuoteQty='50'))
        if self.popup is None:self.advance()

def export_trial(file,result):
    out=csv.writer(file,delimiter=';')
    out.writerow(['Simülasyon','Dönem','24 saat bitiş TSİ','Strateji','Günlük değişim USDT',
                  'Dönem net kapalı','Açık tahmin','Dönem toplam','Ek kayma toplam','Kapanan','Kazanan',
                  'Azami düşüş %','En uzun zarar serisi','Parite sayısı','Pariteler',
                  'Kontrolde pozitif senaryo','Senaryo sayısı','En kötü senaryo USDT','Çıkarılan parite'])
    def number(x):return f'{x:.8f}'.replace('.',',')
    symbols=' | '.join(result['symbols'])
    for i,name in enumerate(lab.NAMES):
        impact=lab.sensitivity(result,i)
        scenario=[impact[0],impact[1],number(impact[2]),'Hariç '+impact[3]] if impact else ['']*4
        for day,change in zip(result['daily'],lab.changes(result,i)):
            m=day['models'][i]
            out.writerow(['Sanal','Seçim' if day['phase']=='train' else 'Kontrol',pnl.stamp(day['end']),name,
                          number(change),number(m['net']),number(m['mark']),number(lab.total(m)),
                          number(m['stress']),m['closed'],m['wins'],number(m['dd']),m['streak'],result['count'],'Pariteler '+symbols,*(scenario if day['end']==result['end'] else ['']*4)])


class TrialBars(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(90)
        self.setMouseTracking(True)
        self.values=[]
    def display(self,result,index):
        self.days=result['daily'] if result else []
        self.values=list(lab.changes(result,index)) if result else []
        self.update()
    def paintEvent(self,event):
        if not self.values:return
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        step=self.width()/len(self.values)
        top=max(map(abs,self.values)) or 1
        p.setPen(pen(LINE));p.drawLine(0,35,self.width(),35)
        for j,(v,day) in enumerate(zip(self.values,self.days)):
            x=step*j
            if j and day['phase']!=self.days[j-1]['phase']:
                p.setPen(pen(B));p.drawLine(QPointF(x,1),QPointF(x,88))
            height=abs(v)*32/top
            width=min(step*.64,47)
            p.fillRect(QRectF(x+(step-width)/2,35-height if v>0 else 35,width,max(1,height)),QColor(color(v)))
            p.setFont(fnt(11));p.setPen(QColor(SUB))
            p.drawText(QRectF(x,69,step,19),Qt.AlignCenter,pnl.stamp(day['end'])[:2])
        p.end()
    def mouseMoveEvent(self,event):
        i=int(event.position().x()*len(self.values)/max(self.width(),1))
        if 0<=i<len(self.values):
            d=self.days[i]
            phase='Seçim' if d['phase']=='train' else 'Kontrol'
            QToolTip.showText(event.globalPosition().toPoint(),f"{phase}   •   {pnl.stamp(d['end'])} TSİ\n24 saat   {self.values[i]:+.4f} USDT",self)


class WeekWindow(QWidget):
    _busy=threading.Lock()
    _cooldown=0.

    def __init__(self,owner,days=7):
        super().__init__(owner,Qt.Window)
        self.owner=owner
        self.setObjectName('base');self.setAttribute(Qt.WA_StyledBackground)
        self.days=days
        cut=4 if days==7 else 20
        self.checkdays=days-cut
        self.setWindowTitle(updater.BRAND+f'   /   {days} günlük karşılaştırma')
        self.setMinimumSize(970,640);self.resize(1100,735)
        root=box(self,gap=8,m=16)
        self.result=None
        self.export=btn('CSV kaydet',self.save)
        self.run=btn('Yeniden hesapla',self.start,'main')
        row(root,Mark(),label(f'{days} günlük karşılaştırma',22,T,True),None,label('SANAL   /   USDT',12,A,True),self.export,self.run)
        self.status=label('',13,SUB);root.addWidget(self.status)
        panel=card(root,pad=14)
        self.summary=label('',16,T,True);self.summary.setWordWrap(True);panel.addWidget(self.summary)
        self.risk=label('',13,G,True);self.risk.setWordWrap(True);panel.addWidget(self.risk)
        self.period=label('',12,SUB);panel.addWidget(self.period)
        self.tbl=table(['Strateji',f'İlk {cut} gün ≈','Kapanan¹',f'Son {self.checkdays} gün ≈','Kapanan²','Ek kayma ≈','Düşüş²','Zarar serisi²','Son pozisyon'])
        self.tbl.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self.tbl.setMinimumHeight(200)
        self.tbl.setFont(fnt(12))
        root.addWidget(self.tbl,1)
        self.graph=TrialBars()
        self.details=label('Günlük değişim',13,T,True)
        row(root,self.details,None,label('24 saatlik K/Z    •    Mavi çizgi kontrol başlangıcı    •    Ayrıntı için üzerine gelin',12,SUB))
        root.addWidget(self.graph)
        self.sensitivity=label('',12,B,True)
        self.sensitivity.setWordWrap(True)
        root.addWidget(self.sensitivity)
        self.tbl.selectionModel().currentRowChanged.connect(self.chart)
        notes=QScrollArea()
        notes.setWidgetResizable(True);notes.setFrameShape(QFrame.NoFrame)
        notes.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        notes.setMinimumHeight(54);notes.setMaximumHeight(97)
        body=QWidget();body.setObjectName('base');layout=box(body,gap=4,m=0)
        notes.setWidget(body)
        root.addWidget(notes)
        for line in [
            '¹ Seçim ve ² kontrol ayrı ayrı 30 USDT ile başlar. İşlem başına 7 USDT. Zarar serisi, art arda zararla kapanan en fazla işlem sayısıdır.',
            'K/Z açık işlemin tahmini çıkışını içerir. Ek kayma sütunu aynı işlemlerde her yönde %0,05 yerine %0,10 kayma ile net sonucu gösterir.',
            'Her yönde %0,10 komisyon ve yarım makas %0,05. Paritelerin en az %60’ı son saatte yükselmiş olmalı. Aynı mumda stop önce sayılır.',
            'Bugünkü pariteler geçmişi temsil etmeyebilir. Modeller hacme göre sıralanmış sinyalleri kullanır. Sonuçlar canlı emirleri değiştirmez.']:
            note=label(line,12,SUB);note.setWordWrap(True);layout.addWidget(note)
        self.q=queue.Queue()
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll)
        self.start()
    def start(self):
        if self.timer.isActive():return
        if max(WeekWindow._cooldown,getattr(self.owner,'slow',0))>time.monotonic():
            self.status.setText('Binance sorgu sınırı. Birkaç dakika sonra tekrar deneyin.')
            self.export.setEnabled(self.result is not None)
            return
        if not WeekWindow._busy.acquire(False):
            self.status.setText('Diğer test tamamlanınca yeniden hesaplayın.')
            self.export.setEnabled(self.result is not None)
            return
        self.export.setEnabled(False);self.result=None;self.risk.clear();self.sensitivity.clear()
        self.graph.display(None,0);self.details.setText('Günlük değişim')
        symbols=[r[0] for r in self.owner.strategy]
        self.run.setEnabled(False);self.timer.start(150)
        self.summary.setText('Kapalı 15 dakikalık mumlar kontrol ediliyor…')
        self.period.setText('');self.status.setText('Binance Spot verisi bekleniyor…');fill(self.tbl,[])
        q=self.q;days=self.days
        def worker():
            try:q.put(('ok',insights.week(symbols,C,lambda msg:q.put(('progress',msg)),days)))
            except C.Slow:
                WeekWindow._cooldown=time.monotonic()+300
                q.put(('error','Binance sorgu sınırı. En az beş dakika sonra tekrar deneyin.'))
            except ValueError as e:q.put(('error',str(e) if str(e).startswith(('En az','Kesintisiz')) else 'Piyasa verisi doğrulanamadı.'))
            except Exception:q.put(('error','Veri alınamadı. Bağlantıyı kontrol edin.'))
            finally:WeekWindow._busy.release()
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        while not self.q.empty():
            kind,r=self.q.get_nowait()
            if kind=='progress':self.status.setText(r);continue
            self.timer.stop();self.run.setEnabled(True)
            if kind=='error':
                self.summary.setText(r);self.status.setText('Test tamamlanamadı');return
            self.status.setText(f"{r['count']} USDT paritesi   •   15 dk   •   120 mum hazırlık   •   {self.days*96} mum test")
            self.period.setText('TSİ    '+pnl.stamp(r['start'])+'    /    Kontrol başlangıcı '+pnl.stamp(r['split'])+'    /    Bitiş '+pnl.stamp(r['end']))
            self.result=r
            self.export.setEnabled(True)
            strong=lab.resilient(r)
            self.risk.setText('Ek kaymayla her iki dönemde de artıda   •   '+(', '.join(strong) or 'Hiçbir model'))
            i=lab.leader(r)
            self.summary.setText('İlk dönemde kârla öne çıkan bir model yok.' if i is None else
                f"İlk dönem lideri   {lab.NAMES[i]}     •     Son {self.checkdays} gün   {lab.total(r['test'][i]):+.4f} USDT     •     Ek kaymayla   {lab.stressed(r['test'][i]):+.4f} USDT")
            def cash(x):return (f'{x:+.4f}',color(x))
            fill(self.tbl,[[n,cash(lab.total(a)),str(a['closed']),cash(lab.total(b)),str(b['closed']),cash(lab.stressed(b)),f"%{b['dd']:.2f}",str(b['max_streak']),b['pos']['symbol'] if b['pos'] else '—']
                           for n,a,b in zip(lab.NAMES,r['train'],r['test'])])

            self.tbl.setCurrentIndex(self.tbl.model().index(i if i is not None else 0,0))
            self.chart()
    def chart(self,*args):
        if not self.result:return
        i=self.tbl.currentIndex().row()
        if i<0:return
        self.graph.display(self.result,i)
        impact=lab.sensitivity(self.result,i)
        if impact:
            n,count,worst,symbol=impact
            self.sensitivity.setText(f'Kontrol dönemi, ek kayma   •   Her seferinde bir parite çıkarıldığında {n}/{count} sonuç pozitif. En düşük K/Z {symbol} hariç {worst:+.4f} USDT.')
        else:self.sensitivity.setText('Tek parite çıkarma testi için en az 31 parite gerekli.')
        values=self.graph.values[-self.checkdays:]
        self.details.setText(f'{lab.NAMES[i]}   •   Kontrolde en kötü gün   {min(values):+.4f} USDT')
    def save(self):
        if not self.result:return
        path,_=QFileDialog.getSaveFileName(self,'Sanal raporu kaydet',f"CODEGA-test-{self.days}gun-{self.result['end']}.csv",'CSV (*.csv)')
        if not path:return
        try:
            with open(path,'w',encoding='utf-8-sig',newline='') as file:export_trial(file,self.result)
        except OSError:QMessageBox.warning(self,'CSV','Dosya kaydedilemedi.')


class Comparison(QWidget):
    def __init__(self,owner):
        super().__init__(owner,Qt.Window)
        self.owner=owner
        self.setObjectName('base');self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(updater.BRAND+'   /   Strateji laboratuvarı')
        self.resize(1150,766);self.setMinimumSize(1010,640)
        root=box(self,gap=12,m=18)
        self.weekwindows={}
        self.mode=combo(['Canlı deneme','Geçmiş mumlar','Kâr filtreleri','Çıkış testi','Fırsat radarı'],'Fırsat radarı')
        self.mode.setMinimumWidth(165)
        row(root,Mark(),label('Strateji laboratuvarı',22,T,True),None,label('SANAL   /   EMİR GÖNDERMEZ',12,A,True),btn('7 günlük test',self.showweek),btn('30 günlük test',lambda:self.showweek(30)),self.mode)
        self.range=label('',13,SUB)
        root.addWidget(self.range)
        self.stats=table(['Strateji','Pozisyon','Kapanan','Başarı','Net K/Z','Açık ≈','Toplam ≈','En kötü','Düşüş','Ücret','Kayma'])
        self.normal_headers=self.stats.model().headers
        self.stats.setFixedHeight(238 if self.mode.currentIndex()==4 else 206)
        self.stats.setFont(fnt(12))
        root.addWidget(self.stats)
        notes=card(root,pad=11)
        self.guide=notes.parentWidget()
        self.line1=label('',13,T,True);notes.addWidget(self.line1)
        self.line2=label('',12,SUB);notes.addWidget(self.line2)
        self.line3=label('',12,B,True);notes.addWidget(self.line3)
        self.note=label('',12,G);self.note.setWordWrap(True);notes.addWidget(self.note)
        trial=card(root,pad=11)
        self.trialguide=trial.parentWidget()
        self.summary=label('',13,T,True);self.summary.setWordWrap(True);trial.addWidget(self.summary)
        for msg in [
            'Ortak giriş   •   Tarananların ≥ %60’ı son saatte yükseldi, hacim ≥ 2,5×. 30 USDT sanal bakiye, işlem başına 7 USDT. Hedef +%4, stop −%2.',
            'Dar makas ≤ %0,05   •   Fiyat sınırı, satış kotasyonunun son mum kapanışını en fazla %0,10 aşmasına izin verir.',
            'Fark = önlenen zarar − kaçan kâr. Yalnızca kapanışlar sayılır. Elenen işlem bitene kadar nakitte kalınır. Her yönde %0,10 ücret ve %0,05 kayma.']:
            x=label(msg,12,SUB);x.setWordWrap(True);trial.addWidget(x)
        panel=card(root,pad=11)
        self.rotateguide=panel.parentWidget()
        self.edge=label('',14,T,True)
        self.edge.setWordWrap(True);panel.addWidget(self.edge)
        self.extra=label('',12,B,True)
        self.extra.setWordWrap(True);panel.addWidget(self.extra)
        self.bursts=label('',12,G);self.bursts.setWordWrap(True);panel.addWidget(self.bursts)
        for msg in ('30 USDT / hesap   •   İki pozisyonda 7’şer USDT   •   Hızlı hedef net %0,10   •   Stop −%2   •   Her yönde %0,10 ücret ve %0,05 kayma.',
                    'Dinamik model, hedef görüldükten sonra zirveden %0,4 geri çekilmede veya üst üste iki düşüşte çıkar. Maliyet sütunları yalnız kapananlar içindir.'):
            tip=label(msg,12,SUB);tip.setWordWrap(True);panel.addWidget(tip)
        row(root,label('Sanal işlem günlüğü',16,T,True),None,label('TSİ   /   USDT   •   Son 250 hareket',12,SUB))
        self.log=table(['Tarih ve saat','Strateji','Hareket','Parite','Fiyat','RSI','Hacim ×','Net K/Z'])
        self.normal_log=self.log.model().headers
        self.log.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        root.addWidget(self.log,1)
        self.foot=label('Net K/Z kapanan işlemlerdir. Düşüş, ölçülen toplam değerin zirvesinden en büyük gerilemedir. Ücret ve kayma sonuca dahildir.',12,SUB)
        root.addWidget(self.foot)
        self.mode.currentIndexChanged.connect(self.render)
        self.clock=QTimer(self);self.clock.timeout.connect(self.render);self.clock.start(3000)

    def showweek(self,days=7):
        if days not in self.weekwindows:self.weekwindows[days]=WeekWindow(self.owner,days)
        w=self.weekwindows[days]
        w.showNormal();w.raise_();w.activateWindow()

    def render(self):
        if not self.isVisible():return
        matched=self.mode.currentIndex()==2
        rotate=self.mode.currentIndex()==4
        self.stats.setFixedHeight(238 if rotate else 206)
        self.rotateguide.setVisible(rotate)
        self.guide.setVisible(not matched and not rotate)
        self.trialguide.setVisible(matched)
        if rotate:
            self.render_opportunity()
            return
        if matched:
            self.render_matched()
            return
        self.stats.columns(self.normal_headers);self.log.columns(self.normal_log)
        self.stats.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.foot.setText('Net K/Z kapanan işlemlerdir. Düşüş, ölçülen toplam değerin zirvesinden en büyük gerilemedir. Ücret ve kayma sonuca dahildir.')
        fast=self.mode.currentIndex()==3
        self.line1.setText('Aynı Radar sinyalleri   •   Brüt %4 ve iki masraf sonrası hedef   •   Her hesap tek pozisyon izler' if fast else 'Radar sinyali   /   Güçlü hacim ≥ 2,5×   /   Dengeli RSI 52–62     •     Her stratejide aynı anda tek pozisyon')
        self.line2.setText('30 USDT başlangıç   •   7 USDT / işlem   •   Stop −%2   •   Her yönde varsayılan komisyon %0,10 ve kayma %0,05')
        self.line3.setText('Hızlı hedeflerde %0,3 miktar payı varsayılır. Canlı fiyat adımları, emir sırası ve oturum bütçesi modellenmez.' if fast else 'Hedef +%4   •   +%2 sonrası zirvenin %1 altında iz süren stop   •   60 dakika sonunda çıkış')
        hist=self.mode.currentIndex()==1
        book=self.owner.quicklab if fast else self.owner.replay if hist else self.owner.lab
        info='Veri bekleniyor…'
        if book and book.started:
            info=pnl.stamp(book.started)+'    →    '+pnl.stamp(book.last)+'    •    '+(str(book.count)+' parite' if hist else str(self.owner.labcount)+' çift son taramada')
        if not hist and book and book.last and time.time()*1000-book.last>90000:info+='   •   Güncel fiyat bekleniyor'
        self.range.setText(info)
        self.note.setText((book.error if book else '') or (
            'Bugünkü pariteler, geçmiş 15 dk mumları. Sinyalden sonraki açılış, %0,10 varsayımsal makas. Hedef ve stop aynı mumdaysa stop önce sayılır. Seçim yanlılığı vardır.' if hist else
            'Sinyalden sonraki alış ve satış fiyatları örneklenir. Aradaki hareketler kaçabilir. Borsa emir kuralları ve oturum kilitleri modellenmez.'))
        def money(x):return (f'{x:+.4f}',color(x))
        lines=[]
        if book and book.started:
            stale=not hist and time.time()*1000-book.last>90000
            for name,a in zip(book.names,book.accounts):
                n=a['closed'];p=a['pos']
                unknown=p and (a['missing'] or stale)
                lines.append([name,p['symbol'] if p else '—',str(n),f"%{100*a['wins']/n:.1f}" if n else '—',
                    money(a['net']),'—' if unknown else money(a['mark']),'—' if unknown else money(a['net']+a['mark']),
                    money(a['worst']) if n else '—',f"%{a['dd']:.2f}",f"{a['fees']:.4f}",f"{a['slip']:.4f}"])
        fill(self.stats,lines)
        fill(self.log,[[pnl.stamp(ts)[0:5]+' '+pnl.stamp(ts)[-8:],name,(kind,R if kind=='Stop' else A if kind=='Hedef' else B),symbol,fmt(price),f'{rsi:.1f}',f'{vol:.2f}',money(net) if net is not None else '—'] for ts,name,kind,symbol,price,rsi,vol,net in (book.events if book else [])])

    def render_opportunity(self):
        trial=self.owner.opportunities
        now=int(time.time()*1000)
        fresh=trial.last and 0<=now-trial.last<=60000
        period=(pnl.stamp(trial.started)+'   →   '+pnl.stamp(trial.last)) if trial.started else 'Fiyat bekleniyor'
        self.range.setText(trial.error or f'{period}   •   {trial.seen} sinyal   •   '+('Piyasa örnekleri güncel' if fresh else 'Yeni ölçüm bekleniyor'))
        self.stats.columns(['Model','Açık pariteler','Nakit','Kapanan','Kazanan','Net K/Z','Açık ≈','Toplam ≈','Düşüş','Komisyon','Makas','Kayma'])
        for j in (0,1):self.stats.horizontalHeader().setSectionResizeMode(j,QHeaderView.ResizeToContents)
        self.log.columns(['TSİ','Model','Parite','Hareket','Sıra','Fiyat','Artış %','Hız ×','Net K/Z'])
        def money(v):return '—' if v is None else (f'{v:+.4f}',color(v))
        lines=[]
        totals=[]
        for (name,*_),a in zip(opportunity.MODES,trial.books):
            snap=opportunity.snapshot(a,now)
            if len(totals) in trial.paused:
                snap.update(mark=None,total=None)
            totals.append(snap['total'])
            lines.append([name,' / '.join(a['pos']) or '—',f"{snap['cash']:.2f}",str(a['closed']),str(a['wins']),
                money(a['net']) if a['closed'] else '—',money(snap['mark']) if a['pos'] else '—',
                money(snap['total']) if a['closed'] or a['pos'] else '—',f"%{a['dd']:.2f}",f"{a['closed_fees']:.4f}",
                f"{a['spread_cost']:.4f}",f"{a['slippage']:.4f}"])
        fill(self.stats,lines)
        def diff(i,j):
            if i in trial.paused or j in trial.paused:return '—'
            return '—' if totals[i] is None or totals[j] is None else f'{totals[i]-totals[j]:+.4f}'
        if any(a['closed'] for a in trial.books):
            self.edge.setText(f'Çift − tek 7   {diff(1,0)} USDT    •    Çift − tek 14   {diff(1,2)} USDT    •    Dinamik − çift   {diff(3,1)} USDT')
        else:self.edge.setText('İlk kapanış bekleniyor. İlk dört sanal hesap aynı sinyalleri izliyor.')
        a=trial.books[1]
        self.extra.setText(f"Tek yer doluyken çiftte kapanan {a['matched']}   •   Kaçan +{a['missed']:.4f}   /   Önlenen zarar {a['avoided']:.4f} USDT   •   Dinamikte geri verilen kâr {trial.books[3]['giveback']:.4f}")
        if trial.paused or (not fresh and any(a['pos'] for a in trial.books)):
            self.edge.setText('Fiyat eksik veya eski   •   Etkilenen sanal hesaplar yeni giriş için güncel fiyat bekliyor.')
        timed=trial.books[opportunity.ROTATE]
        status='Yeni sinyal bekleniyor'
        for symbol,pos in timed['pos'].items():
            minutes=max(0,(pos['time']-pos['opened'])//60000)
            status=f'{symbol} • {minutes} dk • '
            if not fresh or opportunity.ROTATE in trial.paused:status+='Fiyat bekleniyor'
            elif minutes<120:status+=f'{120-minutes} dk kaldı'
            else:status+='Net %0,10 bekleniyor'
        self.extra.setText(self.extra.text()+f"\nSanal 2 sa   •   {status}   /   {timed['timed']} süre çıkışı   •   Net {timed['timed_net']:+.4f} USDT")
        pending=[f'{s} +%{move:.2f} ({speed:.1f}×)' for s,ts,_,move,speed in trial.pending[:3] if 0<=now-ts<=60000]
        self.bursts.setText('Yeni sinyaller   •   '+'   /   '.join(pending) if pending else 'USDT   •   40–85 sn içinde ≥ %0,30 artış, ≥ 30 işlem, ≥ 3× hız ve ≤ %0,15 makas aranıyor.')
        fill(self.log,[[pnl.stamp(ts)[:5]+' '+pnl.stamp(ts)[-8:],name,s,reason,'2' if second else '1',fmt(price),f'{move:+.2f}',f'{speed:.1f}',money(net)]
                        for ts,name,s,reason,second,price,move,speed,net in trial.events])
        self.foot.setText('Emir beklerken   •   '+((trial.waiting+' satış stopu izlenirken diğer pariteler sanal olarak deneniyor.') if fresh and trial.waiting else 'Başka bir paritede alım denemek için açık satış stopu bekleniyor.'))

    def render_matched(self):
        m=self.owner.matched
        now=int(time.time()*1000)
        results=list(m.results(now))
        closed=results[0]['closed']
        info=pnl.stamp(m.started)+'   →   '+pnl.stamp(m.last) if m.started else 'İlk fiyat bekleniyor'
        if m.last and not 0<=now-m.last<=60000:info+='   •   Fiyat verisi eski'
        self.range.setText(info+'   /   '+(m.error or m.status))
        self.stats.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.stats.columns(['Kural','Pozisyon','Kapanan','Elenen','Net K/Z','Fark','Önlenen','Kaçan kâr','Ek kayma','Açık ≈','Düşüş'])
        self.stats.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self.log.columns(['TSİ','Hareket','Parite','Fiyat','Hacim ×','Makas %','Kapanışa %','Filtre','Net K/Z'])
        def cash(x):return '—' if x is None else (f'{x:+.4f}',color(x))
        lines=[]
        for i,r in enumerate(results):
            n=r['closed']
            lines.append([r['name'],r['position'],str(n),str(r['skipped']),cash(r['net']) if n else '—',
                cash(r['delta']) if i and closed else '—',f"{r['avoided']:.4f}" if i and closed else '—',
                f"{r['missed']:.4f}" if i and closed else '—',cash(r['stress']) if n else '—',
                cash(r['mark']) if r['position']!='—' else '—',f"%{r['dd']:.2f}"])
        fill(self.stats,lines)
        if closed:
            self.summary.setText(f"{closed} ortak kapanış   •   Temel model {results[0]['net']:+.4f} USDT   •   İki filtre birlikte {results[3]['delta']:+.4f} USDT fark yarattı.")
        else:self.summary.setText('İlk sanal kapanış bekleniyor. Henüz kârlılık sonucu yok.')
        def passed(flags):
            return 'İkisi' if flags[3] else 'Makas' if flags[1] else 'Fiyat' if flags[2] else 'Hiçbiri'
        fill(self.log,[[pnl.stamp(ts)[:5]+' '+pnl.stamp(ts)[-8:],kind,symbol,fmt(price),f'{vol:.2f}',f'{spread:.3f}',f'{premium:+.3f}',passed(flags),cash(net)] for ts,kind,symbol,price,vol,spread,premium,flags,net in m.events])
        self.foot.setText('Günlük temel modelin işlemlerini gösterir. Ek kayma, kapanan işlemlerin her yönde %0,10 kaymayla tahmini netidir. Ölçümler arasında fiyat hareketleri kaçabilir.')


class SpotRadar(QWidget):
    def __init__(self,owner):
        super().__init__(owner,Qt.Window)
        self.owner=owner
        self.setObjectName('base');self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(updater.BRAND+'   /   Altcoin radarı')
        self.resize(1200,750);self.setMinimumSize(980,570)
        root=box(self,gap=11,m=16)
        self.status=label('',12,SUB)
        row(root,Mark(),label('Altcoin radarı',22,T,True),label('BINANCE SPOT   /   İZLEME',12,A,True),None,self.status)
        summary=box(None,True,9);root.addLayout(summary)
        self.metrics=[]
        for title,col in [('Aktif parite',T),('Baz varlık',B),('Güncel fiyat',A),('Ani hareket',G),('Veri bekleyen',SUB)]:
            panel=card(summary,1,11);panel.addWidget(label(title,12,SUB,True))
            v=label('—',21,col,True);panel.addWidget(v);self.metrics.append(v)
        self.search=QLineEdit();self.search.setClearButtonEnabled(True);self.search.setPlaceholderText('Varlık veya parite ara')
        self.quote=combo(['Tüm piyasalar'],'Tüm piyasalar')
        self.group=combo(['Tümü','Ani hareket','24 sa yükselen','24 sa düşen','Favoriler','Veri bekleyen','Makas ≤ %0,15'],'Tümü')
        self.sort=combo(['Hız çarpanı','İşlem / dk','5 dk yükseliş','15 dk yükseliş','24 sa yükseliş','24 sa düşüş','24 sa işlem','Dar makas'],'Hız çarpanı')
        self.single=QCheckBox('Varlık başına tek satır')
        row(root,self.search,self.quote,self.group,self.sort,self.single)
        self.tbl=table(['Parite','Son fiyat','Kısa %','5 dk %','15 dk %','24 sa %','İşlem/dk','Hız ×','Makas %','Durum'])
        self.tbl.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self.tbl.setFont(fnt(12));root.addWidget(self.tbl,1)
        self.tbl.doubleClicked.connect(self.openpair)
        self.prev=btn('‹  Önceki',lambda:self.turn(-1))
        self.next=btn('Sonraki  ›',lambda:self.turn(1))
        self.page=0;self.count=label('',12,SUB)
        row(root,self.count,None,self.prev,self.next,btn('Grafikte aç',self.openpair,'main'))
        tips=label('Kısa değişim son 10–85 saniyelik ölçümdür. 5 ve 15 dakika sütunları veri biriktikçe dolar. Hız, son işlem sıklığının günlük ortalamaya oranıdır. Sıralama alım sinyali değildir.',12,SUB)
        tips.setWordWrap(True);root.addWidget(tips)
        self.search.textChanged.connect(self.reset)
        for c in (self.group,self.sort,self.quote):c.currentIndexChanged.connect(self.reset)
        self.single.toggled.connect(self.reset)
        self.timer=QTimer(self);self.timer.timeout.connect(self.expire);self.timer.start(5000)
    def expire(self):
        if self.isVisible() and time.time()-self.owner.feed.universe.updated>90:self.render()
    def turn(self,delta):
        self.page+=delta;self.render();self.tbl.scrollToTop()
    def reset(self,*_):
        self.page=0;self.render();self.tbl.scrollToTop()
    def openpair(self,*_):
        i=self.tbl.currentIndex().row()
        if i<0 or not self.tbl.symbol(i):return
        s=self.tbl.symbol(i)
        if s not in self.owner.tick or time.time()-self.owner.feed.universe.updated>90:
            self.status.setText('Bu parite için güncel fiyat bekleniyor.');return
        self.owner.choose(s);self.hide();self.owner.reveal()
    def render(self):
        if not self.isVisible():return
        feed=self.owner.feed.universe
        data=feed.snapshot
        fresh=bool(self.owner.mov) and time.time()-feed.updated<=90
        if not fresh:data=[universe.Pair(p.symbol,p.base,p.quote) for p in data]
        self.status.setText('Son ölçüm   '+time.strftime('%H:%M:%S',time.localtime(feed.updated)) if fresh else 'Güncel veri bekleniyor')
        quotes=sorted({p.quote for p in data},key=lambda x:(x not in ('USDT','TRY','USDC'),x))
        if quotes!=getattr(self,'quotes',None):
            self.quotes=quotes
            old=self.quote.currentText()
            self.quote.blockSignals(True);self.quote.clear();self.quote.addItems(['Tüm piyasalar',*quotes]);self.quote.setCurrentText(old);self.quote.blockSignals(False)
        live=sum(p.tick is not None for p in data)
        for v,n in zip(self.metrics,(len(data),len({p.base for p in data}),live,sum(p.fast for p in data),len(data)-live)):v.setText(str(n))
        pairs=universe.select(data,self.search.text(),self.quote.currentText() if self.quote.currentIndex()>0 else '',self.group.currentIndex(),self.sort.currentIndex(),self.single.isChecked(),self.owner.selwatch)
        total=len(pairs);last=max(0,(total-1)//100)
        self.page=max(0,min(last,self.page))
        self.prev.setEnabled(self.page>0);self.next.setEnabled(self.page<last)
        self.count.setText(f'{total} sonuç    •    Sayfa {self.page+1} / {last+1}    •    Grafiği açmak için çift tıkla')
        records=[]
        for p in pairs[100*self.page:100*self.page+100]:
            r=p.tick
            if not r:records.append([p.symbol]+['—']*8+['Bekliyor']);continue
            vals=[(pct(x),color(x)) for x in (r[4],p.five,p.fifteen,r[10])]
            speed=r[6] if (r[8] or 0)>=40 and (r[5] or 0)*r[8]/60>=30 else None
            records.append([(p.symbol,G if p.symbol in self.owner.selwatch else T),fmt(r[3]),*vals,
                '—' if r[5] is None else f'{r[5]:.1f}',('—' if speed is None else f'{speed:.1f}×',G if p.fast else SUB),
                '—' if r[7] is None else f'{r[7]:.3f}',(r[2],G if p.fast else SUB)])
        fill(self.tbl,records)

class WalletWindow(QWidget):
    def __init__(self,owner):
        super().__init__(owner,Qt.Window)
        self.owner=owner;self.balances=None;self.stamp=0;self.loading=False
        if owner is None:
            self.feed=C.Pulse()
            try:self.cfg=json.loads((C.folder/'ekran.json').read_text(encoding='utf8'))
            except Exception:self.cfg={}
            self.mov=[]
        self.results=queue.Queue();self.rev=0
        self.setObjectName('base');self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(updater.BRAND+'   /   Spot cüzdan')
        self.resize(1120,650);self.setMinimumSize(920,520)
        root=box(self,m=18,gap=13)
        self.mask=QCheckBox('Tutarları gizle');self.mask.setChecked(bool((owner or self).cfg.get('hide')))
        self.go=btn('Yenile',self.fetch,'main')
        row(root,Mark(),label('Spot cüzdan',22,T,True),label('BINANCE   /   SALT OKUNUR',12,A,True),None,self.mask,self.go)
        self.info=label('Bakiye sorgulanıyor…',12,SUB)
        root.addWidget(self.info)
        grid=box(None,True,10);root.addLayout(grid);self.figures=[]
        for title,tint in [('Toplam ≈ USDT',T),('Serbest ≈ USDT',A),('Kilitli ≈ USDT',G),('Serbest USDT',B)]:
            panel=card(grid,1,12);panel.addWidget(label(title,12,SUB,True))
            n=label('—',20,tint,True);self.figures.append(n);panel.addWidget(n)
        self.search=QLineEdit();self.search.setPlaceholderText('Varlık ara');self.search.setClearButtonEnabled(True)
        self.filter=combo(['Tüm bakiyeler','Kilitli olanlar','Serbest olanlar','Değerlenemeyenler'],'Tüm bakiyeler')
        self.count=label('',12,SUB)
        row(root,self.search,self.filter,None,self.count)
        self.tbl=table(['Varlık','Serbest','Kilitli','Toplam','Fiyat ≈ USDT','Değer ≈ USDT','Fiyat kaynağı'])
        self.tbl.setFont(fnt(12));root.addWidget(self.tbl,1)
        self.note=label('',12,G);self.note.setWordWrap(True);root.addWidget(self.note)
        msg=label('Serbest değer, diğer coinlerin de tahmini karşılığını içerir. Serbest USDT yalnızca kullanılabilir USDT bakiyesidir. Açık emirlerdeki tutarlar kilitli olabilir. Fiyatı bulunmayan varlıklar toplama girmez.',12,SUB)
        msg.setWordWrap(True);root.addWidget(msg)
        self.mask.toggled.connect(self.render);self.search.textChanged.connect(self.render);self.filter.currentIndexChanged.connect(self.render)
        self.clock=QTimer(self);self.clock.timeout.connect(self.poll);self.clock.start(300)
        self.auto=QTimer(self);self.auto.timeout.connect(self.fetch);self.auto.start(30000)
    def fetch(self):
        if self.loading or not self.isVisible():return
        if not C.vault.exists():
            self.balances=None;self.render();self.info.setText('API sekmesinden hesabınızı bağlayın.');return
        self.info.setText('Binance Spot bakiyeleri yenileniyor…')
        self.loading=True;self.go.setEnabled(False)
        rev=self.rev
        def task():
            try:
                result=wallet.read()
                if self.owner is None:
                    try:self.mov=self.feed.fetch()
                    except Exception:self.mov=[]
            except Exception as exc:
                result='-2015' if str(exc)=='Binance hata kodu -2015' else None
            self.results.put((rev,result))
        threading.Thread(target=task,daemon=True).start()
    def poll(self):
        if self.results.empty():return
        rev,result=self.results.get()
        if self.rev!=rev:return
        self.loading=False;self.go.setEnabled(True)
        denied=result=='-2015'
        self.stamp,self.balances=result if result and not denied else (0,None)
        self.render()
        if denied:self.info.setText('Binance −2015 • Hesap erişimi reddedildi. API anahtarı, izinler ve IP kısıtını kontrol edin.')
    def render(self,*_):
        hidden=self.mask.isChecked()
        if self.balances is None:
            fill(self.tbl,[])
            for f in self.figures:f.setText('—')
            self.info.setText('Bakiye alınamadı. Bağlantıyı kontrol edin.')
            self.note.clear();self.count.clear();return
        feed=(self.owner or self).feed.universe
        fresh=bool((self.owner or self).mov) and time.time()-feed.updated<=90
        rows=wallet.portfolio(self.balances,feed.snapshot if fresh else ())
        def num(x,money=False):
            if hidden:return '••••'
            if x is None:return '—'
            if money:return '<0.0001' if 0<x<wallet.D('.0001') else f'{x:,.4f}'
            v=format(x,'f')
            return v.rstrip('0').rstrip('.') if '.' in v else v
        for f,x in zip(self.figures,wallet.summary(rows)):f.setText(num(x,True))
        self.info.setText('Bakiye   '+time.strftime('%H:%M:%S',time.localtime(self.stamp))+'    •    Fiyat   '+(time.strftime('%H:%M:%S',time.localtime(feed.updated)) if fresh else 'bekleniyor')+'    •    Bakiyeler 30 saniyede bir yenilenir')
        self.note.setText(('Kısmi toplam   •   '+str(sum(r['value'] is None for r in rows))+' varlık dahil değil. ' if any(r['value'] is None for r in rows) else '')+'Earn tutarları ayrı tutulur. İşlem masrafları tahmine dahil değildir.')
        mode=self.filter.currentIndex();q=self.search.text().strip().casefold()
        selected=[r for r in rows if q in r['asset'].casefold() and (True,r['locked']>0,r['free']>0,r['value'] is None)[mode]]
        self.count.setText(f'{len(selected)} / {len(rows)} varlık')
        fill(self.tbl,[[r['asset'],(num(r['free']),A),(num(r['locked']),G if r['locked'] else SUB),num(r['total']),num(r['price']),num(r['value'],True),r['route']] for r in selected])
    def closeEvent(self,e):
        self.rev+=1;self.loading=False;self.balances=None;self.go.setEnabled(True);self.render();e.accept()

class UpdateCard(QWidget):
    def __init__(self):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating);self.setAttribute(Qt.WA_QuitOnClose,False)
        self.setObjectName('base');self.setAttribute(Qt.WA_StyledBackground)
        self.setFixedSize(438,202)
        root=box(self,gap=9,m=18)
        self.title=label('CODEGA   /   GÜNCELLEME',12,A,True)
        row(root,self.title,None,btn('×',self.dismiss))
        self.message=label('',18,T,True);root.addWidget(self.message)
        self.detail=label('',12,SUB);self.detail.setWordWrap(True);root.addWidget(self.detail)
        self.progress=QProgressBar();self.progress.setTextVisible(False);self.progress.setFixedHeight(6)
        self.progress.setStyleSheet('QProgressBar{border:0;background:#213650;border-radius:3px}QProgressBar::chunk{background:#50eac5;border-radius:3px}')
        root.addWidget(self.progress)
        self.stage=label('',11,B,True);root.addWidget(self.stage)
        self.timeout=QTimer(self);self.timeout.setSingleShot(True);self.timeout.timeout.connect(self.hide)
        self.pulse=QTimer(self);self.pulse.timeout.connect(self.animate)
        self.phase=0;self.caption=''
        self.muted=False;self.active=False
    def animate(self):
        self.phase=(self.phase+1)%4
        self.stage.setText(self.caption+'  '+('· '*self.phase))
    def hideEvent(self,e):
        self.pulse.stop()
        super().hideEvent(e)
    def dismiss(self):
        self.muted=True;self.hide()
    def display(self,screen,tag,headline,detail,step,percent=None,finish=False,error=False):
        self.timeout.stop()
        self.active=not finish
        self.title.setText('CODEGA   /   '+tag)
        self.message.setText(headline)
        self.detail.setText(detail)
        self.caption=step;self.stage.setText(step)
        self.pulse.stop()
        self.stage.setStyleSheet('color:'+(R if error else B))
        self.progress.setRange(0,0 if percent is None and not finish else 100)
        self.progress.setValue(0 if error else 100 if finish else min(100,percent or 0))
        if not self.muted or error:
            area=screen.availableGeometry()
            self.move(area.right()-self.width()-20,area.top()+22)
            self.show()
        if finish:self.timeout.start(12000 if error else 7000)
        elif self.isVisible():self.pulse.start(300)

class MenuSwitch(QCheckBox):
    """Keep native keyboard, accessible state and click handling."""
    def __init__(self,text):
        super().__init__(text)
        self.setFont(fnt(12,True))
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
    def sizeHint(self):
        return QSize(230,42)
    def minimumSizeHint(self):
        return self.sizeHint()
    def hitButton(self,pos):
        return self.rect().contains(pos)
    def paintEvent(self,event):
        on=self.isChecked()
        active=self.isEnabled()
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        width=self.width()
        edge=A if self.hasFocus() else B if active and self.underMouse() else '#354d65'
        p.setPen(pen(edge))
        p.setBrush(QColor('#192e43' if active else '#132235'))
        p.drawRoundedRect(QRectF(1,1,width-2,40),8,8)
        p.setPen(QColor(T if active else '#c2d1e3'))
        p.drawText(QRectF(10,1,width-109,40),Qt.AlignVCenter|Qt.TextWordWrap,self.text())
        tone=A if on else '#c5d2e5'
        p.setPen(QColor(tone))
        p.drawText(QRectF(width-97,0,50,42),Qt.AlignRight|Qt.AlignVCenter,'Açık' if on else 'Kapalı')
        p.setPen(pen(tone))
        p.setBrush(QColor('#156657' if on else '#23364a'))
        p.drawRoundedRect(QRectF(width-40,13,30,16),8,8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(tone))
        p.drawEllipse(QPointF(width-(18 if on else 32),21),5,5)
        p.end()

class Terminal(QWidget):
    def __init__(self):
        super().__init__();self.setObjectName('base');self.setAttribute(Qt.WA_StyledBackground);self.setWindowTitle(updater.BRAND+' '+updater.CURRENT);self.resize(1550,890);self.setMinimumSize(1120,680)
        self.feed=C.Pulse();self.bus=queue.Queue();self.busy=set();self.mov=[];self.strategy=[];self.tick={};self.slow=0;self.tf='15m'
        self.settings=C.folder/'ekran.json'
        try:self.cfg=json.loads(self.settings.read_text(encoding='utf8'))
        except Exception:self.cfg={}
        self.old=C.legacy();self.trading=False;self.recovering=False;self.stop=threading.Event();self.workid=0;self.selected='BTCUSDT'
        self.order={};self.selwatch=set(self.cfg.get('stars',[]));self.testmode='--test' in sys.argv
        self.lab=lab.Lab(None if self.testmode else C.folder/'sanal-v4.json')
        self.opportunities=opportunity.Opportunities(None if self.testmode else C.folder/'firsat-v2.json')
        self.quicklab=lab.Quick(None if self.testmode else C.folder/'cikis-v1.json')
        self.matched=lab.Matched(None if self.testmode else C.folder/'filtre-v1.json')
        self.labwin=None;self.replay=None;self.labcount=0
        self.planids=();self.lastsignal=set();self.orderread()
        if not self.testmode:
            try:
                for line in reversed((C.folder/'islemler.txt').read_text(encoding='utf8').splitlines()):
                    fields=line.split()
                    if len(fields)>2 and fields[2].isalnum() and fields[2].endswith('USDT'):
                        self.selected=fields[2];break
            except OSError:pass
        self.selected=self.order.get('symbol',self.selected)
        self.scanstamp='Taranıyor';self.orderhint='';self.nextopen=0;self.openstamp=0
        self.top=box(self,m=14,gap=10)
        self.tray=None;self.exiting=False
        self.installed=getattr(sys,'frozen',False) and not self.testmode
        self.started=int(time.time()*1000)
        if self.installed:self.started=continuity.begin(C.folder,C.lock,self.started)
        self.period=None;self.prices=None;self.quoted=0;self.nextquote=0
        self.snapshot=None
        bar=QGridLayout();bar.setContentsMargins(0,0,0,0);self.top.addLayout(bar)
        bar.setColumnStretch(0,1);bar.setColumnStretch(2,1)
        head=box(None,True,8);bar.addLayout(head,0,0);head.addWidget(Mark())
        head.addWidget(label('CODEGA',19,T,True));head.addWidget(label('RADAR - BOT',19,A,True))
        self.version=label(updater.CURRENT+'   /   BINANCE SPOT',12,SUB,True)
        head.addWidget(self.version);head.addStretch()
        self.sessionbox=QFrame();self.sessionbox.setObjectName('sessionBar')
        self.sessionbox.setStyleSheet('#sessionBar{background:#102334;border:1px solid #254659;border-radius:10px}')
        bar.addWidget(self.sessionbox,0,1)
        panel=box(self.sessionbox,True,15,6)
        self.since=label('',11,SUB,True)
        self.at=label('Bekleniyor',11,SUB)
        group=box(None,gap=1);panel.addLayout(group);group.addWidget(self.since);group.addWidget(self.at)
        self.amounts=[]
        for title in ['Gerçekleşen','Açık ≈','Toplam ≈ USDT']:
            group=box(None,gap=1);panel.addLayout(group)
            group.addWidget(label(title,11,SUB,True))
            field=label('—',15,T,True);field.setMinimumWidth(76)
            group.addWidget(field);self.amounts.append(field)
        self.sessionbox.setToolTip('Bot oturumu • TSİ. Açık pozisyonlar alış maliyetine göre değerlenir. Gelecekteki satış ücreti dahil değildir.')
        head=box(None,True,7);bar.addLayout(head,0,2);head.addStretch()
        self.net=label('●  Başlatılıyor',12,G,True);self.clock=label('',13,SUB,True)
        head.addWidget(self.net);head.addWidget(self.clock)
        self.lastfailure=None;self.reportwin=None;self.nextsummary=0;self.summarydata=None
        self.walletwin=None
        head.addWidget(btn('Cüzdan',self.showwallet))
        head.addWidget(btn('Raporlar',self.showreport,'main'))
        self.reloadbtn=btn('Yenile',self.refresh);head.addWidget(self.reloadbtn)
        self.simple=btn('Sade görünüm',self.toggle_simple)
        head.addWidget(self.simple)
        self.strip=box(None,True,10);self.top.addLayout(self.strip)
        self.tickers={};self.nexttrace=0
        for s,c in zip(('BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT'),('#ffad54','#90a6ff','#bc95ff','#ffd25d')):
            self.tickers[s]=Quote(s,c,self.choose);self.strip.addWidget(self.tickers[s],1)
        body=box(None,True,10);self.top.addLayout(body,1)
        left=card(body,26,12);center=QWidget();mid=box(center,False,10);body.addWidget(center,49);right=card(body,26,14)
        self.pulsecount=label('—',11,SUB)
        self.radarwin=None
        row(left,btn('Altcoin radarı',self.spotradar,'main'),None,self.pulsecount)
        self.orbit=Orbit(self.choose);left.addWidget(self.orbit,2)
        self.breadth=Breadth();left.addWidget(self.breadth)
        self.search=QLineEdit();self.search.setPlaceholderText('Parite ara');self.search.setClearButtonEnabled(True)
        self.scope=combo(['Tümü','USDT','TRY','Ani hareket','Favoriler'],self.cfg.get('scope'))
        row(left,self.search,self.scope)
        self.sort=combo(['İşlem hızı','Hız çarpanı','En çok yükselen','En çok düşen','24 saat işlem sayısı'],self.cfg.get('sort'))
        row(left,label('Sıralama',12,SUB),None,self.sort)
        self.market=table(['Parite','Fiyat','24 sa %','Hız ×']);left.addWidget(self.market,6)
        self.market.setToolTip('Hız çarpanı, son ölçümde dakika başına işlem sayısının günlük ortalama hıza oranıdır.')
        self.market.horizontalHeader().setSectionResizeMode(0,QHeaderView.Fixed);self.market.setColumnWidth(0,101)
        self.market.clicked.connect(lambda idx:self.choose(self.market.symbol(idx.row())))
        self.search.textChanged.connect(self.filter)
        self.scope.currentTextChanged.connect(self.filter);self.sort.currentTextChanged.connect(self.filter)
        self.mstat=label('Veri bekleniyor',11,SUB);left.addWidget(self.mstat)
        ch=card(mid,57,14)
        self.pair=label('',19,T,True);self.fav=btn('☆',self.star);self.fav.setFixedWidth(36)
        self.inter=combo(['1m','5m','15m','1h','4h'],self.cfg.get('tf','15m'));self.inter.currentTextChanged.connect(self.changeframe)
        self.inter.hide();self.frames={}
        for i in range(self.inter.count()):
            tf=self.inter.itemText(i);b=btn(tf,lambda t=tf:self.inter.setCurrentText(t));b.setFixedWidth(41);self.frames[tf]=b
        row(ch,self.pair,self.fav,None,*self.frames.values(),gap=4)
        self.price=label('—',27,T,True);self.delta=label('—',13,A,True)
        row(ch,self.price,self.delta,None,label('EMA 9',12,G),label('EMA 21',12,B))
        self.chart=Chart();ch.addWidget(self.chart,1)
        self.focus=btn('Büyüt  ↗',self.expandchart)
        self.focus.setFixedWidth(75)
        self.info=label('Grafiği büyütmek için fare tekerleğini kullanın.',11,SUB);row(ch,self.info,None,self.focus)
        st=card(mid,43,12);self.scanpanel=st.parentWidget()
        self.mode=combo(['Strateji','Sadece sinyaller','Emir günlüğü','Sanal test','Hızlı hareketler'])
        self.mode.currentIndexChanged.connect(self.paintstrategy)
        self.scnt=label('—',12,SUB)
        row(st,label('Tarama',17,T,True),self.scnt,None,btn('Karşılaştır',self.compare,'main'),self.mode)
        self.gate=label('Piyasa filtresi • Veri bekleniyor',12,G,True)
        self.gate.setToolTip('En az 30 strateji paritesi gerekir. Son dört kapanmış 15 dakika aralığında en az %60 yükseliş katılımı aranır. Yalnızca yeni alımları sınırlar.')
        self.audit=insights.ScanAudit()
        self.gate.setWordWrap(True)
        self.gate.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
        row(st,self.gate,btn('Neden?',self.show_audit))
        self.candidates=table(['Parite','Durum','1 sa %','RSI','Hacim ×','Fark %'])
        self.candidates.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self.candidates.clicked.connect(lambda idx:self.candidate(idx.row(),idx.column()));st.addWidget(self.candidates,1)
        self.sstat=label('Strateji taranıyor…',11,SUB);st.addWidget(self.sstat)
        self.tabs=[]
        for i,n in enumerate(['İşlem','Ayarlar','API','Emirler']):
            self.tabs.append(btn(n,lambda i=i:self.tab(i)))
        row(right,*self.tabs)
        self.openbtn=btn('Spot emirleri sorgulanıyor…',self.showopen)
        right.addWidget(self.openbtn)
        self.pairhint=''
        self.pairorders=[]
        self.pairseen=None
        self.pairline=label('',12,SUB,True);self.pairline.setWordWrap(True)
        self.pairline.hide();right.addWidget(self.pairline)
        self.stophint=''
        self.stopwatch=insights.StopMonitor()
        self.stopline=label('',12,G,True);self.stopline.setWordWrap(True)
        self.stopline.hide();right.addWidget(self.stopline)
        self.stopstamp=0
        self.stack=QStackedWidget();right.addWidget(self.stack,1)
        self.pages=[]
        for j in range(4):
            scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            page=QWidget();l=box(page,gap=10,m=3);scroll.setWidget(page);self.stack.addWidget(scroll);self.pages.append(l)
        l,settings,api,orderspage=self.pages;self.initorders(orderspage)
        overview=card(l,0,12);self.overview=overview.parentWidget()
        overview.parentWidget().setStyleSheet('QFrame#panel{background:#11263a;border:1px solid #23465c;border-radius:12px}')
        self.modebadge=label('',12,A,True);self.summarytime=label('',11,SUB)
        row(overview,self.modebadge,None,self.summarytime)
        metrics=box(None,True,8);overview.addLayout(metrics)
        self.figures=[]
        for title in ('Net 24 sa','Açık K/Z ≈'):
            col=box(None,gap=3);metrics.addLayout(col,1)
            col.addWidget(label(title,12,SUB))
            value=label('—',19,T,True);col.addWidget(value);self.figures.append(value)
        self.summarynote=label('',11,SUB);self.summarynote.setWordWrap(True);overview.addWidget(self.summarynote)
        self.cycle=None
        panel=card(l,0,10)
        self.cyclebox=panel.parentWidget()
        self.cyclebox.hide()
        self.cyclehead=label('',13,A,True)
        self.cyclenote=label('',12,T)
        self.cyclelast=label('',12,SUB)
        for field in (self.cyclehead,self.cyclenote,self.cyclelast):
            field.setWordWrap(True)
            panel.addWidget(field)
        self.pause_enabled=True
        self.locknote=label('Oturum açık • İşlem ayarları kilitli',12,B,True)
        self.locknote.setWordWrap(True)
        l.addWidget(self.locknote)
        self.pausebox=MenuSwitch('Zarar koruması • 2 stop / 24 sa')
        self.pausebox.setChecked(True)
        self.pausebox.setToolTip('Yalnızca yeni oturumu etkiler. Pozisyon stopu ve ilk stopta oturum sonu değişmez.')
        self.pausebox.clicked.connect(self.change_pause)
        l.addWidget(self.pausebox)
        self.riskline=label('',12,G,True);self.riskline.setWordWrap(True);l.addWidget(self.riskline)
        self.planbox=card(l,0,10)
        self.planbox.parentWidget().setStyleSheet('QFrame#panel{background:#112339;border:1px solid #25425a;border-radius:10px}')
        self.ordername=label('Yerel emir planı',16,T,True);self.movevalue=label('',15,A,True)
        row(self.planbox,self.ordername,None,self.movevalue)
        self.rangebar=RangeLine();self.planbox.addWidget(self.rangebar)
        self.orderval=[]
        for name in ('Alış limiti','Son fiyat','Satış miktarı'):
            v=label('—',14,A if name=='Hedef' else R if name.startswith('Stop') else T,True);self.orderval.append(v)
            row(self.planbox,label(name,13,SUB),None,v)
        self.dist=label('',12,B);self.dist.setWordWrap(True);self.planbox.addWidget(self.dist)
        self.planbox.setSpacing(6)
        self.pick=btn('Grafikte göster',lambda:self.choose(self.order.get('symbol','BTCUSDT')));l.addWidget(self.pick)
        self.budgetbtn=btn('Oturum sınırları',self.togglebudget)
        l.addWidget(self.budgetbtn)
        self.budgetpanel=QWidget();l.addWidget(self.budgetpanel);limits=box(self.budgetpanel)
        self.budgetpanel.hide()
        self.amount=combo(['6.00','6.50','7.00','7.49'],self.cfg.get('amount','7.49'))
        self.orders=combo(['1','2'],self.cfg.get('orders','2'))
        row(limits,label('Alım başına USDT',12,SUB),None,self.amount)
        self.orderlimit=label('En çok alım',12,SUB)
        row(limits,self.orderlimit,None,self.orders)
        self.loopmode=MenuSwitch('Hedeften sonra otomatik devam')
        self.loopmode.setToolTip('Tek açık işlem. Alım sayısı ve toplam işlem hacmi sınırsız. İlk stopta biter.')
        limits.addWidget(self.loopmode)
        self.loopmode.toggled.connect(self.loop_changed)
        self.netexit=MenuSwitch('Net %0,10 hedefi')
        self.netexit.setChecked(not self.testmode and (C.folder/'net-010.enabled').is_file())
        limits.addWidget(self.netexit)
        self.netexit.toggled.connect(self.net_changed)
        self.amount.currentTextChanged.connect(self.budget);self.orders.currentTextChanged.connect(self.budget)
        self.maxtext=label('',12,G,True);self.maxtext.setWordWrap(True);l.addWidget(self.maxtext)
        self.disclose=label('Hedef +%4  •  Stop −%2\nİlk stopta oturum biter. Zarar stopu aşabilir.',12,SUB);self.disclose.setWordWrap(True);l.addWidget(self.disclose)
        self.details=Insights();l.addWidget(self.details)
        self.nextbook=self.nextsample=0;self.selection_id=0
        l.addStretch()
        self.morebtn=btn('Devamı ↓',self.scroll_menu)
        self.morebtn.setFixedHeight(30)
        right.addWidget(self.morebtn)
        for i in range(self.stack.count()):
            bar=self.stack.widget(i).verticalScrollBar()
            bar.rangeChanged.connect(self.menu_hint)
            bar.valueChanged.connect(self.menu_hint)
        self.stack.currentChanged.connect(self.menu_hint)
        self.menu_hint()
        self.notice=label('',12,G,True);self.notice.setWordWrap(True);right.addWidget(self.notice)
        self.accept=btn('Devam Et  •  Gerçek işlem',self.start,'main');self.accept.setMinimumHeight(41);right.addWidget(self.accept)
        self.halt=btn('Yeni alımları durdur',self.haltfn,'stop');self.halt.setEnabled(False);right.addWidget(self.halt)
        settings.addWidget(label('Ekran ve bildirim',17,T,True))
        self.upcard=UpdateCard();self.manual_check=False;self.newtag=''
        self.nextupdate=0;self.pending=None;self.cached_checked=False;self.child=None;self.retiring=False;self.recheck=0
        self.updateinfo=label('GitHub sürümü denetleniyor…',12,SUB)
        self.updateinfo.setWordWrap(True);settings.addWidget(self.updateinfo)
        settings.addWidget(btn('Güncellemeyi denetle',self.updateNow))
        self.interval=combo(['15','30','60'],self.cfg.get('interval','15'))
        self.cadence=combo(['60','120','300'],self.cfg.get('cadence','60'))
        row(settings,label('Piyasa • sn',13,SUB),None,self.interval)
        row(settings,label('Strateji ekranı • sn',13,SUB),None,self.cadence)
        self.alerts=FillAlerts(self,C.folder/'bildirimler.txt')
        self.switches={}
        for key,txt,d in [('ema','EMA çizgileri',True),('volume','Hacim sütunları',True),('beep','Yeni strateji sinyalinde ses',False),('alerts','Alım ve satış bildirimleri',True),('nearstop','Satış stopuna %0,5 kala uyar',True),('hide','Tutarları gizle',False)]:
            c=MenuSwitch(txt);c.setChecked(self.cfg.get(key,d));settings.addWidget(c);self.switches[key]=c;c.toggled.connect(self.preferences)
        self.autorun=MenuSwitch('Windows ile başlat ve çökünce aç')
        self.autorun.setEnabled(self.installed)
        self.autorun.setChecked(self.installed and continuity.enabled())
        self.autorun.clicked.connect(self.set_startup);settings.addWidget(self.autorun)
        settings.addWidget(btn('Örnek bildirim göster',self.alerts.preview))
        if self.installed:settings.addWidget(btn('Botu tamamen kapat',self.finish))
        settings.addWidget(label('Strateji kuralları',15,T,True))
        hint=label('En az 30 paritenin %60’ı son bir saatte yükselmeli.\n15 dk kapanış > EMA 9 > EMA 21\nRSI 50–70  •  Hacim ≥ 1,5 kat\nSaatlik artış %0–3  •  Giriş makası ≤ %0,15\n\nGörüntü ayarları gerçek emir kurallarını değiştirmez. Hızlanan uygun USDT pariteleri de stratejiye girer. Hız tek başına alım sinyali değildir.',12,SUB)
        hint.setWordWrap(True);settings.addWidget(hint)
        settings.addWidget(btn('Strateji laboratuvarı',self.compare))
        settings.addWidget(btn('Geçmiş test raporu',lambda:self.file('Strateji.html')))
        settings.addWidget(btn('Gece karşılaştırması',lambda:self.file('Gece-karsilastirma.txt')))
        settings.addWidget(btn('Kullanım kılavuzu',lambda:self.file('Kilavuz.txt')))
        settings.addStretch()
        api.addWidget(label('Binance bağlantısı',17,T,True))
        self.keystatus=label('Şifreli kayıt bulundu' if C.vault.exists() else 'Kayıt bulunamadı',12,A);api.addWidget(self.keystatus)
        self.key=QLineEdit();self.secret=QLineEdit()
        for field,n in [(self.key,'API Key'),(self.secret,'Secret Key')]:
            field.setPlaceholderText(n);field.setEchoMode(QLineEdit.Password);api.addWidget(field)
        self.savekey=MenuSwitch('Başarılı testte şifreli sakla');self.savekey.setChecked(True);api.addWidget(self.savekey)
        desc=label('Alanları boş bırakırsanız Windows hesabınızdaki mevcut kayıt kullanılır. Yalnızca kendi HMAC anahtarınızı girin. Çekim ve transfer izni vermeyin.',12,SUB)
        desc.setWordWrap(True);api.addWidget(desc)
        self.testbtn=btn('Emirsiz bağlantı testi',self.probe);api.addWidget(self.testbtn)
        self.teststatus=label('',12,A);self.teststatus.setWordWrap(True);api.addWidget(self.teststatus)
        api.addWidget(btn('Binance API yönetimi',lambda:webbrowser.open('https://www.binance.com/en/my/settings/api-management')))
        api.addWidget(btn('Yerel anahtarı unut',self.forget))
        api.addStretch()
        self.foot=label('Yükleniyor…',12,SUB)
        row(self.top,self.foot,None,label('SPOT    /    USDT    •    15 dk strateji',11,SUB,True))
        self.interval.currentTextChanged.connect(self.preferences);self.cadence.currentTextChanged.connect(self.preferences)
        self.nextmarket=self.nextstrategy=self.nextchart=self.nextlocal=self.nextlegacy=0
        self.first=True;self.tab(3 if self.testmode else 0);self.budget();self.preferences();self.choose(self.selected);self.guard()
        self.layout_mode()
        self.timer=QTimer(self);self.timer.timeout.connect(self.step);self.timer.start(300)

    def spotradar(self):
        if self.radarwin is None:self.radarwin=SpotRadar(self)
        self.radarwin.showNormal();self.radarwin.raise_();self.radarwin.activateWindow();self.radarwin.render()

    def compare(self):
        if self.labwin is None:self.labwin=Comparison(self)
        self.labwin.showNormal();self.labwin.raise_();self.labwin.activateWindow();self.labwin.render()

    def set_startup(self,on):
        try:
            continuity.startup(on)
            if on and not getattr(self,'supervised',False):
                continuity.spawn('--supervise',str(os.getpid()))
                self.supervised=True
        except OSError:
            self.autorun.setChecked(continuity.enabled())
            self.foot.setText('Windows başlangıcı veya yeniden başlatma ayarlanamadı.')

    def setup_tray(self):
        if self.autorun.isChecked():self.set_startup(True)
        if not QSystemTrayIcon.isSystemTrayAvailable():return
        self.tray=QSystemTrayIcon(QApplication.windowIcon(),self)
        self.tray.setToolTip(updater.BRAND)
        self.menu=QMenu(self)
        self.menu.addAction('Radarı aç',self.reveal)
        self.menu.addAction('Spot cüzdan',self.showwallet)
        self.menu.addAction('İşlem geçmişi',self.showreport)
        self.menu.addSeparator()
        self.menu.addAction('Botu tamamen kapat',self.finish)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(lambda reason:self.reveal() if reason==QSystemTrayIcon.Trigger else None)
        self.tray.show()

    def reveal(self):
        self.showMaximized();self.raise_();self.activateWindow()

    def finish(self):
        self.exiting=True
        if not self.close():self.exiting=False
        else:QApplication.quit()

    def layout_mode(self):
        lite=self.cfg.get('simple',False)
        self.simple.setText('Ayrıntılı görünüm' if lite else 'Sade görünüm')
        for q in self.tickers.values():q.setVisible(not lite)
        self.orbit.setVisible(not lite);self.details.setVisible(not lite)
        self.maxtext.setVisible(self.loopmode.isChecked() or not lite or not self.budgetpanel.isHidden())
    def toggle_simple(self):
        self.cfg['simple']=not self.cfg.get('simple',False)
        self.layout_mode();self.preferences()
    def expandchart(self):
        enlarged=self.scanpanel.isVisible()
        self.scanpanel.setVisible(not enlarged)
        self.focus.setText('Daralt  ↙' if enlarged else 'Büyüt  ↗')
    def resizeEvent(self,e):
        super().resizeEvent(e)
        if hasattr(self,'market'):
            width=e.size().width()
            self.version.setVisible(width>=1510);self.clock.setVisible(width>=1850)
            self.net.setVisible(width>=1510);self.reloadbtn.setVisible(width>=1290)
            compact=e.size().width()<1330
            self.market.setColumnHidden(2,compact)
            self.market.setColumnWidth(0,89 if compact else 101)
            self.orbit.setMaximumHeight(120 if e.size().height()<760 else 190)
    def showwallet(self):
        if self.walletwin is None:self.walletwin=WalletWindow(self)
        w=self.walletwin
        if self.cfg.get('hide'):w.mask.setChecked(True)
        w.showNormal();w.raise_();w.activateWindow();w.fetch()

    def showreport(self):
        if self.reportwin is None:self.reportwin=ProfitReport(self,self.cfg.get('hide',False))
        if self.cfg.get('hide'):self.reportwin.mask.setChecked(True)
        self.reportwin.showNormal();self.reportwin.raise_();self.reportwin.activateWindow()
        self.reportwin.fetch()
    def initorders(self,l):
        self.ordersData=[];self.nextorders=0;self.refreshid=0
        self.ordermode=combo(['Tüm açık emirler','Seçili parite geçmişi'])
        self.ordersTitle=label('Spot emirler',17,T,True)
        row(l,self.ordersTitle,None,btn('↻',self.again))
        l.addWidget(self.ordermode)
        self.ordermode.currentIndexChanged.connect(self.again)
        self.orderStatus=label('Binance yanıtı bekleniyor…',12,SUB)
        self.orderStatus.setWordWrap(True);l.addWidget(self.orderStatus)
        self.orderbox=box(None,gap=9);l.addLayout(self.orderbox)
        self.more=btn('Daha fazla göster',self.moreorders);self.more.hide();l.addWidget(self.more)
        l.addWidget(btn('Binance’te açık emirler',lambda:webbrowser.open('https://www.binance.com/en/my/orders/exchange/openorder')))
        l.addStretch();self.pagecap=10
    def moreorders(self):
        self.pagecap+=15;self.paintorders()
    def again(self,*_):
        self.pairseen=None;self.pairorders=[];self.pairhint=''
        self.refreshid+=1;self.nextopen=0;self.nextorders=0;self.pagecap=10
        self.ordersData=[];self.paintorders();self.orderStatus.setText('Binance yanıtı bekleniyor…')
    def showopen(self):
        if not self.testmode and not C.vault.exists():self.tab(2);return
        self.ordermode.setCurrentIndex(0);self.tab(3);self.nextopen=0
    def queryorders(self,history=False):
        rev=self.refreshid;symbol=self.selected if history else ''
        def get():
            if self.testmode:
                return rev,symbol,[dict(symbol='TESTUSDT',type=t,origQty='100',executedQty=v,price='0.085',stopPrice='0.0801',side='SELL',orderListId=1,status='NEW',time=int(time.time()*1000)) for t,v in [('LIMIT_MAKER','25'),('STOP_LOSS','0')]],''
            try:
                if not C.vault.exists():return rev,symbol,[],'API sekmesinde bağlantıyı kaydedin.'
                keys=C.load_keys(C.vault)
                data=C.signed(keys,'allOrders',symbol=symbol,limit=50) if symbol else C.signed(keys,'openOrders')
                return rev,symbol,sorted(data,key=lambda a:(a['time'],a['orderId']),reverse=True),''
            except Exception as e:return rev,symbol,[],friendly(e)
        self.launch('history' if history else 'orders',get)
    def paintorders(self):
        while self.orderbox.count():
            obj=self.orderbox.takeAt(0).widget()
            if obj:obj.deleteLater()
        self.more.setVisible(len(self.ordersData)>self.pagecap)
        hidden=self.cfg.get('hide')
        for a in self.ordersData[:self.pagecap]:
            per,total,filled,remaining=progress(a)
            q=card(self.orderbox,pad=10);q.parentWidget().setStyleSheet('QFrame#panel{background:#152338;border:1px solid #273c55;border-radius:10px}')
            buying=a['side']=='BUY'
            typ={'LIMIT_MAKER':'Limit maker','STOP_LOSS':'Stop piyasa','STOP_LOSS_LIMIT':'Stop limit','MARKET':'Piyasa','LIMIT':'Limit','TAKE_PROFIT':'Kâr al','TAKE_PROFIT_LIMIT':'Kâr al limit'}.get(a['type'],a['type'])
            status={'NEW':'Açık','FILLED':'Tamamlandı','CANCELED':'İptal','PARTIALLY_FILLED':'Kısmi','EXPIRED':'Süresi doldu','PENDING_NEW':'Bekliyor','REJECTED':'Reddedildi','EXPIRED_IN_MATCH':'Sona erdi'}.get(a['status'],a['status'])
            row(q,btn(a['symbol'],lambda s=a['symbol']:self.choose(s)),None,label('ALIŞ' if buying else 'SATIŞ',11,A if buying else R,True),label(status,12,B))
            stop=float(a.get('stopPrice',0));px=float(a.get('price',0))
            row(q,label(typ,12,T,True),None,label(('Tetik '+fmt(stop)) if stop else (fmt(px) if px else 'Piyasa'),13,G,True))
            if stop and px and 'LIMIT' in a['type']:q.addWidget(label('Limit fiyatı  '+fmt(px),12,SUB))
            bar=QProgressBar();bar.setRange(0,10000);bar.setValue(round(100*per) if per is not None else 0);bar.setTextVisible(False);bar.setFixedHeight(6)
            bar.setStyleSheet('QProgressBar{background:#304259;border:0;border-radius:3px}QProgressBar::chunk{background:#52efc1;border-radius:3px}')
            q.addWidget(bar)
            hide=lambda n:'•••' if hidden else n
            row(q,label('Dolan  '+hide(filled)+' / '+hide(total),12,T),None,label(f'%{per:.2f}' if per is not None else '—',13,A,True))
            row(q,label(('Kalan  ' if a['status'] in ('NEW','PARTIALLY_FILLED','PENDING_NEW') else 'Dolmayan  ')+hide(remaining),12,SUB),None,label(time.strftime('%d.%m  %H:%M',time.localtime(a['time']/1000)),11,SUB))
            if a.get('orderListId',-1)>=0:q.addWidget(label('Bağlı grup   •   '+str(a['orderListId'])[-6:],11,B))

    def file(self,n):
        p=(Path(sys.executable).parent if getattr(sys,'frozen',False) else Path.cwd()/'outputs')/n
        if p.exists():os.startfile(str(p))
        else:self.foot.setText(n+' bulunamadı.')
    def menu_hint(self,*_):
        bar=self.stack.currentWidget().verticalScrollBar()
        self.morebtn.setVisible(bar.maximum()>0)
        self.morebtn.setText('Devamı ↓' if bar.value()<bar.maximum() else 'Başa dön ↑')
    def scroll_menu(self):
        bar=self.stack.currentWidget().verticalScrollBar()
        bar.setValue(bar.value()+max(1,bar.pageStep()-48) if bar.value()<bar.maximum() else 0)
    def togglebudget(self):
        self.budgetpanel.setVisible(self.budgetpanel.isHidden());self.budgetlabel();self.layout_mode()
    def loop_changed(self,checked):
        self.orderlimit.setVisible(not checked)
        self.orders.setVisible(not checked)
        self.orders.setEnabled(not checked and not self.trading)
        self.budget()
        self.layout_mode()
        self.guard()
    def budgetlabel(self):
        if self.loopmode.isChecked():
            self.budgetbtn.setText('Sürekli   •   '+self.amount.currentText()+' USDT / alım   '+('Göster' if self.budgetpanel.isHidden() else 'Gizle'))
            return
        self.budgetbtn.setText('Alım sınırı   •   '+self.orders.currentText()+' × '+self.amount.currentText()+' USDT   '+('Göster' if self.budgetpanel.isHidden() else 'Gizle'))
    def net_changed(self,checked):
        if not self.testmode:
            try:
                flag=C.folder/'net-010.enabled'
                if checked:flag.write_text('0.001','ascii')
                else:flag.unlink(missing_ok=True)
            except OSError:
                self.netexit.blockSignals(True)
                self.netexit.setChecked(flag.is_file())
                self.netexit.blockSignals(False)
                QMessageBox.warning(self,'Çıkış hedefi','Ayar kaydedilemedi.')
        self.budget()
    def budget(self,*_):
        goal='Net %0,10 hedefi • Komisyon ve kalan miktar dahil. Küçük kârlar stop zararını karşılamayabilir.' if self.netexit.isChecked() else 'Brüt hedef +%4'
        self.disclose.setText('Yeni oturum   •   '+goal+'\nStop −%2 • İlk stopta oturum biter. Yeni alım için net nakit artışı ≥ %0,10 olmalı. Kâr garanti edilmez.')
        self.budgetlabel()
        self.details.amount=self.amount.currentText()
        self.lastfailure=None
        if self.loopmode.isChecked():
            self.maxtext.setText('Alım adedi ve toplam hacim sınırsız • Tek pozisyon')
            self.disclose.setText(goal+'\nYeni alım için satıştan net nakit artışı ≥ %0,10 olmalı. Ücretler birikir. İlk stopta oturum biter.')
        else:self.maxtext.setText('Oturum toplamı ≤ %.2f USDT + ücret'%(float(self.amount.currentText())*int(self.orders.currentText())))
        self.preferences()
    def preferences(self,*_):
        if not hasattr(self,'switches'):return
        opts={k:c.isChecked() for k,c in self.switches.items()}
        self.details.hidden=opts["hide"];self.details.render_data()
        self.cfg.update(**opts,interval=self.interval.currentText(),cadence=self.cadence.currentText(),tf=self.inter.currentText(),sort=self.sort.currentText(),scope=self.scope.currentText(),stars=list(self.selwatch),orders=self.orders.currentText(),amount=self.amount.currentText())
        self.chart.ema=opts['ema'];self.chart.volume=opts['volume'];self.chart.update()
        if not self.testmode:
            try:self.settings.write_text(json.dumps(self.cfg,ensure_ascii=False),encoding='utf8')
            except OSError:self.foot.setText('Ayarlar kaydedilemedi.')
        if opts['hide'] and self.walletwin:self.walletwin.mask.setChecked(True)
        if opts['hide']:self.teststatus.clear()
        if opts['hide'] or (not opts['alerts'] and not opts['nearstop']):self.alerts.clear()
        else:
            self.alerts.pending[:]=[o for o in self.alerts.pending if opts['nearstop' if o.get('nearStop') else 'alerts']]
        self.orderdisplay()
        self.render_summary()
        self.paintorders()
    def tab(self,i):
        self.stack.setCurrentIndex(i);self.guard()
        if i==3:
            if self.ordermode.currentIndex():self.nextorders=0
            else:self.nextopen=0
        for k,b in enumerate(self.tabs):b.setStyleSheet('background:#183e40;color:#52efc1;border-color:#28625e' if i==k else '')
    def show_stops(self):
        watch=self.stopwatch
        self.stophint=''
        if not watch.orders:
            self.stopline.hide()
            return
        now=time.time()
        fresh,warnings=watch.check(self.feed.snap[-1] if self.feed.snap and self.tick else {},now)
        self.stopline.show()
        if not fresh:
            self.stopline.setText('Stop mesafesi için güncel emir ve fiyat bekleniyor.')
            self.stopline.setStyleSheet('color:'+G)
            return
        gap,symbol,price,stop=fresh[0]
        if not self.cfg.get('hide'):
            self.stophint=f'   |   Stop mesafesi %{gap:.3f}'+(' (en yakın)' if len(watch.orders)>1 else '')
        extra='   •   Eksik fiyat' if len(fresh)<len(watch.orders) else ''
        text='Stop seviyesi görüldü • Emirleri kontrol edin' if gap<=0 else f'Stopa mesafe %{gap:.3f}'
        if self.order and self.pair_status(time.monotonic())[0]!='matched':
            extra+='   •   Planla eşleşme yok'
            self.stophint=''
        self.stopline.setText(f'{symbol}   •   {text}'+extra)
        self.stopline.setStyleSheet('color:'+(R if gap<=C.D('0.5') else SUB))
        if warnings and self.cfg.get('nearstop',True) and not self.testmode:
            d,s,_,_=warnings[0]
            self.alerts.pending.append(dict(nearStop=True,more=len(warnings)-1,gap=d,symbol=s,updateTime=int(now*1000)))
            if self.alerts.popup is None:self.alerts.advance()
    def orderread(self):
        try:self.order=json.loads(C.lock.read_text(encoding='utf8')) if C.lock.exists() else {}
        except Exception:self.order={}
        if not isinstance(self.order,dict):self.order={}
        self.planids=insights.plan_ids(self.order,C.folder/'islemler.txt') if self.order else ()

    def pair_status(self,now):
        return insights.exit_pair(self.order,self.planids,self.pairorders,self.pairseen,now)

    def draw_pair(self,now):
        status,note=self.pair_status(now)
        if status=='none' and C.lock.exists():
            status,note='unknown','Yerel emir kaydı okunamadı'
        self.pairline.setVisible(status!='none')
        self.pairline.setText(note)
        self.pairline.setStyleSheet('color:'+({'matched':A,'check':R}.get(status,G)))
        hint={'matched':'Hedef + stop eşleşti','check':'Çıkışları kontrol et','unknown':'Çıkışlar doğrulanamadı'}.get(status)
        self.pairhint='   |   '+hint if hint else ''

    def orderdisplay(self):
        o=self.order;symbol=o.get('symbol');v=self.tick.get(symbol)
        self.planbox.parentWidget().setVisible(bool(symbol))
        self.ordername.setText(symbol if symbol else 'Bekleyen kayıt yok')
        self.pick.setEnabled(bool(symbol))
        def num(k):
            try:return float(o[k])
            except Exception:return None
        px=v[3] if v else None;base=num('workingPrice')
        stop,target=num('pendingBelowStopPrice'),num('pendingAbovePrice')
        valid=bool(stop and target and base and stop<base<target)
        self.rangebar.levels=(stop,base,target,px or base) if valid else None
        self.rangebar.setVisible(valid and bool(px));self.rangebar.update()
        move=100*(px/base-1) if px and base else None
        self.movevalue.setText(pct(move) if move is not None else '')
        self.movevalue.setStyleSheet('color:'+color(move))
        self.chart.levels=(stop,base,target) if valid and symbol==self.selected else None
        self.chart.update()
        self.pick.setText(('Grafikte göster   •   '+symbol) if symbol!=self.selected and symbol else 'Plan grafikte')
        self.pick.setVisible(bool(symbol and symbol!=self.selected))
        for i in range(2,5):
            layout=self.planbox.itemAt(i).layout()
            for j in (0,2):layout.itemAt(j).widget().setVisible(bool(symbol))
        for j,(q,n) in enumerate(zip(self.orderval,[base,px,num('pendingQuantity')])):
            q.setText('•••' if j==2 and self.cfg.get('hide') else fmt(n))
        gap=(px/stop-1)*100 if valid and px else None
        self.dist.setStyleSheet('color:'+(R if gap is not None and gap<=.5 else B))
        self.dist.setText(('Stopa mesafe '+pct(gap)+'   •   Yerel plan') if gap is not None else (('Stop '+fmt(stop)+'   /   Hedef '+fmt(target)) if valid else 'Açık emirleri üstteki sayaçtan kontrol edin.'))
    def star(self):
        self.selwatch.symmetric_difference_update({self.selected});self.fav.setText('★' if self.selected in self.selwatch else '☆');self.filter()
    def choose(self,s):
        if s!=self.details.symbol:
            self.selection_id+=1;self.nextbook=self.nextsample=time.monotonic()+.25
            self.details.clear(s)
        self.selected=s
        for symbol,q in self.tickers.items():q.active=symbol==s;q.update()
        for frame,b in self.frames.items():
            b.setStyleSheet('background:#18433f;color:#72f8ce;border-color:#2c7568;padding:1px' if frame==self.inter.currentText() else 'background:transparent;border:none;color:#9ab0c7;padding:1px')
        self.orderdisplay()
        if self.ordermode.currentIndex():self.again()
        self.pair.setText(s);self.fav.setText('★' if s in self.selwatch else '☆')
        self.chart.bars=[];self.chart.msg='Mumlar yükleniyor…';self.chart.update();self.nextchart=0;self.updateprice()
    def changeframe(self,*_):
        self.choose(self.selected);self.preferences()
    def updateprice(self):
        x=self.tick.get(self.selected)
        self.price.setText(fmt(x[3]) if x else '—')
        self.delta.setText(('24 sa   '+pct(x[10])) if x else 'Veri bekleniyor')
        self.delta.setStyleSheet('color:'+color(x[10] if x else 0))
    def filter(self,*_):
        q=self.search.text().strip().upper();sc=self.scope.currentText();sort=self.sort.currentIndex()
        data=[r for r in self.mov if q in r[0] and (sc=='Tümü' or sc==r[1] or sc=='Favoriler' and r[0] in self.selwatch or sc=='Ani hareket' and r[2] in ('Yukarı','Aşağı','Yoğun'))]
        data.sort(key=lambda r:((r[5] or 0,r[6] or 0,r[10],-r[10],r[9])[sort],r[9]),reverse=True)
        fill(self.market,[[(r[0],G if r[0] in self.selwatch else T),fmt(r[3]),(pct(r[10]),color(r[10])),('—' if r[6]==None else f'{r[6]:.1f}×',G if (r[6] or 0)>=3 else SUB)] for r in data])
        self.pulsecount.setText(str(len(data))+' / '+str(len(self.feed.pairs))+' çift')
        if _ and hasattr(self,'switches'):self.preferences()
    def candidate(self,i,j):
        if self.mode.currentIndex() in (0,1,4):self.choose(self.candidates.symbol(i))
    def show_audit(self):
        QMessageBox.information(self,'Tarama özeti',self.gate.text()+'\n\n'+self.audit.report(time.time()))

    def draw_gate(self,record=False):
        ready,note=self.audit.describe(self.strategy,time.time(),record=record)
        self.gate.setText(note)
        self.gate.setStyleSheet('color:'+(A if ready else G))

    def paintstrategy(self,*_):
        if not hasattr(self,'candidates'):return
        mode=self.mode.currentIndex();tbl=self.candidates
        if mode==4:
            tbl.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents);tbl.columns(['Parite','Süre','Fiyat %','İşlem/dk','Hız ×','Makas %'])
            rows=[x for x in self.mov if (x[8] or 0)>=40 and x[5] is not None]
            rows.sort(key=lambda x:(abs(x[4])/x[8],x[5]),reverse=True)
            fill(tbl,[[x[0],f'{x[8]:.0f} sn',(pct(x[4]),color(x[4])),f'{x[5]:.0f}',f'{x[6]:.1f}×' if x[6] else '—',f'{x[7]:.3f}' if x[7]!=None else '—'] for x in rows])
            self.sstat.setText('Dakikalık mutlak fiyat hareketine göre • Tüm Spot' if rows else 'İlk ölçüm için en az 40 sn bekleniyor')
            return
        self.sstat.setText('Kapanmış 15 dk mumlar    •    '+self.scanstamp)
        if mode in [2,3]:
            tbl.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch);tbl.columns(['Yerel günlük  •  TSİ' if mode==2 else 'Sanal karşılaştırma  •  Gerçek hesap verisi içermez'])
            lines=[]
            try:
                if mode==2:
                    for l in (C.folder/'islemler.txt').read_text(encoding='utf8').splitlines()[-100:][::-1]:
                        if 'Gönderim {' in l:
                            a=json.loads(l[l.index('{'):]);l=l[:19]+'    '+a['symbol']+'   /   Alış limiti '+fmt(float(a['workingPrice']))
                        if '[' in l:l=l.split('[')[0]+'Emir numaraları alındı'
                        lines.append(l)
                else:
                    path=(Path(sys.executable).parent if getattr(sys,'frozen',False) else Path.cwd()/'outputs')/'Gece-karsilastirma.txt'
                    lines=[l for l in path.read_text(encoding='utf-8-sig').splitlines() if l]
            except Exception:pass
            fill(tbl,[[l] for l in lines] or [['Henüz kayıt yok']]);return
        tbl.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents);tbl.columns(['Parite','Durum','1 sa %','RSI','Hacim ×','Makas %'])
        rows=C.ranked_signals(self.strategy)
        fill(tbl,[[x[0],(x[5],A if x[5]=='İzle' else SUB),(pct(x[6]),color(x[6])),f'{x[7]:.1f}',f'{x[8]:.2f}',f'{x[4]:.3f}'] for x in rows if mode==0 or x[5]=='İzle'])
    def refresh(self):
        self.nextmarket=self.nextstrategy=self.nextchart=self.nextsummary=self.nextbook=self.nextsample=0;self.paintstrategy();self.again()
    def launch(self,kind,fn):
        if kind in self.busy:return
        self.busy.add(kind)
        def work():
            try:self.bus.put((kind,fn(),0))
            except (C.Slow,C.Limit):self.bus.put((kind,None,300))
            except Exception:self.bus.put((kind,None,30))
        threading.Thread(target=work,daemon=True).start()
    def draw_session(self):
        now=int(time.time()*1000)
        self.since.setText('Oturum K/Z  '+pnl.stamp(self.started)[:5]+'  '+pnl.stamp(self.started)[-8:-3])
        data=self.period
        self.snapshot=None
        note='API bağlı değil' if not C.vault.exists() and not self.testmode else 'Hesaplanıyor…'
        if data:
            when,rows,warnings=data
            active=any(r['active'] for r in rows)
            if warnings:note='Eksik veri'
            elif now-when>120000:note='Veri eski'
            elif active and (not self.quoted or now-self.quoted>15000):note='Fiyat bekleniyor'
            else:
                self.snapshot=pnl.totals(data,self.prices if active else None)
                note='Son '+pnl.stamp(self.quoted if active else when)[-8:] if self.snapshot else 'Eksik fiyat'
        elif self.nextsummary and C.vault.exists():note='Bağlantı yok'
        self.at.setText(note)
        hidden=self.cfg.get('hide')
        for field,value in zip(self.amounts,self.snapshot or (None,)*3):
            field.setText('••••' if hidden else '—' if value is None else f'{value:+.4f}')
            field.setStyleSheet('background:transparent;color:'+(SUB if hidden or value is None else color(value)))

    def change_pause(self,enabled):
        if self.trading or self.child or C.lock.exists() or self.old:
            self.pausebox.setChecked(self.pause_enabled)
            return
        if not enabled:
            reply=QMessageBox.question(self,'Alım molası',
                'Yalnızca bir sonraki oturum için iki stop sonrası mola kapatılsın mı?\n'
                'Bekleme süresi dolmadan gerçek alım başlatabilirsiniz. Kayıplar artabilir.\n'
                'Pozisyon stopu korunur. İlk stopta oturum biter. Bu seçim işlem başlatmaz.',
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
            enabled=reply!=QMessageBox.Yes or self.trading or self.child is not None or C.lock.exists() or self.old
        self.pause_enabled=bool(enabled)
        self.pausebox.setChecked(self.pause_enabled)
        self.guard()

    def reset_pause(self):
        self.pause_enabled=True
        self.pausebox.setChecked(True)

    def render_summary(self):
        self.draw_session()
        available=C.vault.exists() or self.testmode
        self.overview.setVisible(available)
        data=self.summarydata if available else None
        self.summarytime.setText(pnl.stamp(data[0])[-8:] if data else '')
        paused=C.entry_pause(pause_enabled=self.pause_enabled)
        text='PİYASA İZLEME' if not available else ('EMİR TAKİBİ' if self.order and self.trading else 'EMİR KONTROLÜ' if self.order else 'YENİ ALIM KAPALI' if paused else 'OTURUM AÇIK' if self.trading else 'İZLEME')
        self.modebadge.setText('●  '+text)
        self.modebadge.setStyleSheet('color:'+(G if paused else A))
        self.riskline.setVisible(bool((paused or not self.pause_enabled) and available))
        self.riskline.setText(paused or ('Alım molası kapalı • Yalnızca bu oturum • İlk stopta biter' if not self.pause_enabled else ''))
        values=[None,None];note='Bu cihazda API bağlantısı yok.' if not available else 'Rapor bekleniyor…'
        if data:
            _,rows,warnings=data
            active=[r for r in rows if r['active']]
            if not insights.summary_fresh(data[0],int(time.time()*1000)):
                note='24 saatlik rapor eski • Güncel sonuç bekleniyor'
            elif not warnings:
                values=[sum(r['net'] for r in rows) if rows else None,sum(r['mark'] for r in active) if active and all(r['mark'] is not None for r in active) else None]
                note=('USDT   •   '+str(sum(r['net']>0 for r in rows))+' kârlı   /   '+str(sum(r['net']<0 for r in rows))+' zararlı') if rows else 'Son 24 saatte kayıtlı işlem yok.'
            else:note='Eksik veri   •   Raporlar bölümünü kontrol edin.'
        elif available and self.nextsummary:note='Rapor alınamadı. Bağlantıyı kontrol edin.'
        self.summarynote.setText(note)
        hidden=self.cfg.get('hide')
        for widget,n in zip(self.figures,values):
            widget.setText('••••' if hidden else '—' if n is None else f'{n:+.4f}')
            widget.setStyleSheet('color:'+(SUB if hidden else color(n)))
    def guard(self):
        self.render_summary()
        self.pausebox.setEnabled(not (self.trading or self.child or self.old or C.lock.exists()))
        pause=C.entry_pause(pause_enabled=self.pause_enabled) if not C.lock.exists() and C.vault.exists() else ''
        self.locknote.setVisible(self.trading)
        blocked=bool(pause) or self.old or self.trading or self.testmode or self.child is not None
        self.accept.setEnabled(not blocked and self.stack.currentIndex()==0 and C.vault.exists())
        self.halt.setEnabled(self.trading and not self.stop.is_set());self.halt.setText('Takibi durdur' if self.recovering else 'Yeni alımları durdur')
        self.amount.setEnabled(not self.trading);self.orders.setEnabled(not self.trading and not self.loopmode.isChecked())
        self.loopmode.setEnabled(not self.trading and not C.lock.exists())
        self.netexit.setEnabled(not self.trading)
        self.accept.setVisible(not self.trading and self.stack.currentIndex()==0 and C.vault.exists() and not pause)
        self.halt.setVisible(self.trading)
        self.accept.setText('Devam Et  •  Emir kontrolü' if C.lock.exists() else ('Sürekli başlat  •  Gerçek işlem' if self.loopmode.isChecked() else 'Devam Et  •  Gerçek işlem'))
        if not self.pause_enabled and not C.lock.exists():
            self.accept.setText(('Sürekli başlat' if self.loopmode.isChecked() else 'Başlat')+' • Gerçek işlem • Mola kapalı')
        if self.old:self.notice.setText('Önceki sürüm açık. Bu ekran izleme modunda.')
        elif not self.trading and not C.vault.exists():self.notice.setText('Piyasa izleme   •   Hesap bağlı değil.')
        elif not self.trading and C.lock.exists():self.notice.setText('Takip yeniden denenecek. Yeni alım kapalı.' if self.recheck else 'Önceki emir doğrulanacak. Bu adım yeni alım açmaz.')
        elif not self.trading and pause:self.notice.setText('Alım molası aktif • İşlem sekmesinden yönetebilirsiniz.' if 'stop / 24 sa' in pause else pause)
        elif not self.trading and self.lastfailure:
            self.notice.setText(self.lastfailure)
        elif not self.trading:
            self.notice.setText(('Gerçek işlem   •   ' +self.maxtext.text()) if self.stack.currentIndex()==0 else 'Başlatmak için İşlem sekmesindeki tutarları inceleyin.')
    def reset_summary(self):
        self.reset_pause()
        if self.walletwin:self.walletwin.close()
        self.accountrev=getattr(self,'accountrev',0)+1
        self.summarydata=self.period=None;self.nextsummary=0
        if self.reportwin:self.reportwin.close();self.reportwin=None
    def forget(self):
        if self.trading or 'probe' in self.busy:return
        if QMessageBox.question(self,'Kaydı unut','Yerel kayıt silinsin mi? Binance anahtarı etkin kalacak.')==QMessageBox.Yes:
            try:C.vault.unlink(missing_ok=True)
            except OSError:self.teststatus.setText('Kayıt silinemedi.');return
            self.reset_summary();self.key.clear();self.secret.clear();self.again();self.keystatus.setText('Kayıt yok');self.guard()
    def probe(self):
        if self.trading or self.testmode:return
        amount=self.amount.currentText()
        key=self.key.text();secret=self.secret.text();save=self.savekey.isChecked();self.testbtn.setEnabled(False)
        self.teststatus.setText('Bağlantı kontrol ediliyor…')
        self.key.setEnabled(False);self.secret.setEnabled(False)
        def run():
            try:
                keys=C.read_pair([key,secret]) if key or secret else C.load_keys(C.vault)
                report=C.balance_report(keys,amount)
                if save and key:C.store_keys(C.vault,keys)
                return report
            except Exception as e:return friendly(e)
        self.launch('probe',run)
    def restore(self):
        if self.testmode or self.trading or self.child or self.old or not C.lock.exists() or not C.vault.exists():return
        self.start(track_only=True)
    def start(self,track_only=False):
        if track_only and not C.lock.exists():return
        if self.child or self.old or self.trading or self.testmode or (not track_only and self.stack.currentIndex()!=0) or 'probe' in self.busy:return
        if track_only or C.lock.exists():self.reset_pause()
        pause_enabled=self.pause_enabled
        if not C.lock.exists() and C.entry_pause(pause_enabled=pause_enabled):self.guard();return
        if C.legacy():self.old=True;self.guard();return
        self.lastfailure=None;self.trading=True;self.recovering=track_only or C.lock.exists();self.stop.clear();self.guard();self.testbtn.setEnabled(False);self.stack.widget(2).setEnabled(False)
        n=int(self.orders.currentText());amount=self.amount.currentText();existing=self.recovering;quick=self.netexit.isChecked()
        self.notice.setText('Emir kaydı sorgulanıyor…' if existing else 'Oturum doğrulanıyor…')
        continuous=self.loopmode.isChecked() and not existing
        self.cycle=insights.SessionView('Yalnızca takip' if existing else 'Sürekli' if continuous else f'Standart • En çok {n} alım')
        self.cycle.observed=time.monotonic()
        self.draw_cycle(self.cycle.observed)
        self.titleinfo()
        def run():
            try:
                keys=C.load_keys(C.vault)
                if existing:
                    resume(keys,self.bus,self.stop)
                elif not C.lock.exists():
                    C.trade(keys,self.stop,TradeBus(self.bus),n,amount,quick=quick,continuous=continuous,pause_enabled=pause_enabled)
                else:raise ValueError('Emir kontrolü gerekli')
            except Exception as e:
                self.bus.put(('tradeerror',friendly(e),0))
                if existing and not self.stop.is_set():self.bus.put(('retrywatch',None,0))
            finally:self.bus.put(('done','',0))
        threading.Thread(target=run,daemon=True).start()
    def haltfn(self):
        self.recheck=0;self.stop.set();self.titleinfo();self.halt.setEnabled(False);self.notice.setText('Yeni alımlar durdu. Gönderilmiş emirler Binance’te kalır.')
    def updateNow(self):
        self.upcard.muted=False
        if self.upcard.active:
            self.upcard.show();return
        self.manual_check=True
        self.upcard.display(self.screen(),'v'+updater.CURRENT,'Sürüm denetleniyor','GitHub üzerindeki son kararlı sürüm aranıyor.','1 / 5    •    Kontrol')
        if 'update' not in self.busy:self.nextupdate=0

    def update_progress(self,stage,tag,done,total):
        self.newtag=tag
        card=self.upcard
        title='v'+updater.CURRENT+'   →   '+tag
        if stage=='found':
            if not self.manual_check:card.muted=False
            card.display(self.screen(),title,'Yeni sürüm bulundu','İndirme başlıyor. Mevcut sürüm çalışmaya devam ediyor.','1 / 5    •    Yeni sürüm')
        elif stage=='download':
            percent=int(100*done/total) if total else None
            amount=f'{done/1048576:.1f} MB'+(f' / {total/1048576:.1f} MB    •    %{percent}' if total else '')
            card.display(self.screen(),title,'Güncelleme indiriliyor',amount,'2 / 5    •    İndirme',percent)
        elif stage=='verify':
            card.display(self.screen(),title,'İmza doğrulanıyor','İndirilen dosyanın yayıncı imzası kontrol ediliyor.','3 / 5    •    Doğrulama')

    def update_failure(self,reason):
        self.upcard.display(self.screen(),'v'+updater.CURRENT,reason,'Mevcut sürüm çalışmaya devam ediyor. Otomatik olarak yeniden denenecek.','Güncelleme tamamlanamadı',finish=True,error=True)

    def updates(self,now):
        if self.testmode or not getattr(sys,'frozen',False):return
        if self.retiring:return
        if self.child:
            if self.child.poll() is not None or now>self.deadline:
                C.transition.release()
                self.child=None;self.pending=None;self.nextupdate=now+120
                self.setEnabled(True);self.guard()
                self.updateinfo.setText('Devir doğrulanamadı. Mevcut sürüm çalışıyor.')
                self.foot.setText(self.updateinfo.text())
                self.update_failure('Sürüm geçişi doğrulanamadı')
            elif self.ready.exists():
                self.retiring=True
                self.stop.set()
                try:self.ready.unlink(missing_ok=True)
                except OSError:pass
                self.timer.stop()
                self.close()
                QApplication.quit()
            return
        if self.pending:
            if self.trading and not self.recovering and self.loopmode.isChecked():
                self.updateinfo.setText('Güncelleme hazır • Sürekli oturum bitince uygulanacak.')
                self.upcard.detail.setText(self.updateinfo.text())
                return
            if self.old or 'probe' in self.busy or self.key.text() or self.secret.text():
                self.updateinfo.setText('Güncelleme hazır. Önceki sürüm veya API girişi bekleniyor.')
                self.upcard.detail.setText(self.updateinfo.text())
                return
            if not C.transition.acquire(blocking=False):
                self.updateinfo.setText('Emir kaydı tamamlanınca güncellenecek.')
                self.upcard.detail.setText(self.updateinfo.text())
                return
            try:
                self.ready=C.folder/('ready-'+uuid.uuid4().hex)
                self.child=updater.launch(self.pending,self.ready.name)
                self.deadline=now+100;self.setEnabled(False)
                if self.installed:self.upcard.display(self.screen(),self.newtag,'Yeni sürüm başlatılıyor','Açık emir kaydı varsa doğrulanacak. Hazır olana kadar eski sürüm korunur.','4 / 5    •    Güvenli geçiş')
                self.updateinfo.setText('Yeni sürüm açık emir kaydını denetliyor…')
                self.foot.setText(self.updateinfo.text())
            except Exception:
                C.transition.release()
                self.pending=None;self.child=None;self.setEnabled(True)
                self.updateinfo.setText('Güncelleme başlatılamadı.')
                self.update_failure('Yeni sürüm açılamadı')
        elif now>=self.nextupdate and 'update' not in self.busy:
            self.nextupdate=now+900
            self.updateinfo.setText('GitHub sürümü denetleniyor…')
            directory=Path(sys.executable).parent
            first=not self.cached_checked;self.cached_checked=True
            def notify(*progress):
                self.bus.put(('update_progress',progress,0))
            self.launch('update',lambda:(updater.cached(directory) if first else None) or updater.check(directory,notify=notify))
    def draw_cycle(self,now):
        if not self.cycle:return
        self.cyclebox.show()
        head,note,last=self.cycle.lines(now,self.trading and self.stop.is_set())
        self.cyclehead.setText(head)
        self.cyclenote.setText(note)
        delayed=self.cycle.delayed(now) and not self.stop.is_set()
        if self.cyclenote.property('late')!=delayed:
            self.cyclenote.setProperty('late',delayed)
            self.cyclenote.setStyleSheet('color:'+(G if delayed else T))
        self.cyclelast.setText('Son sonuç   /   '+last if last else '')
        self.cyclelast.setVisible(bool(last))
        self.cyclebox.setToolTip('\n'.join(t+'   '+msg for t,msg in self.cycle.history))

    def titleinfo(self):
        self.setWindowTitle(updater.BRAND+' '+updater.CURRENT+'   /   Binance Spot Radar'+('   |   Yalnızca takip' if self.recovering else '   |   Sürekli' if self.trading and self.loopmode.isChecked() and not self.stop.is_set() else '')+self.orderhint+self.pairhint+('' if self.cfg.get('hide') else self.stophint)+'    •    '+self.scanstamp)
    def step(self):
        now=time.monotonic()
        deadline=now+.035
        while not self.bus.empty() and time.monotonic()<deadline:
            kind,v,err=self.bus.get();self.busy.discard(kind);stamp=time.strftime('%H:%M:%S')
            if err==300:self.slow=now+300
            if kind=='replay':
                self.replay=v
                if not v:self.lab.error='Geçmiş mumlar hesaplanamadı.'
            elif kind=='summary':
                self.nextsummary=now+90
                self.prices=None;self.quoted=self.nextquote=0
                if v and v[0]==getattr(self,'accountrev',0):
                    self.summarydata,self.period=v[1]
                    self.quoted=self.period[0]
                else:self.summarydata=self.period=None;self.nextsummary=now+30
                self.render_summary()
            elif kind=='quote':
                self.nextquote=now+(err or 5)
                if v and v[0] is self.period:
                    self.prices=v[1];self.quoted=int(time.time()*1000)
                elif not v:self.quoted=0
                self.draw_session()
            elif kind=='update_progress':
                self.update_progress(*v)
            elif kind=='update':
                self.pending=v
                if v:
                    self.newtag='v'+v[0].stem.removeprefix('CODEGA-RADAR-BOT-')
                    if not self.upcard.active:self.upcard.muted=False
                    self.upcard.display(self.screen(),self.newtag,'Güncelleme hazır','Dosya doğrulandı. Geçiş için emir kaydı kontrol ediliyor.','3 / 5    •    İmza doğrulandı')
                elif err and (self.upcard.active or self.manual_check):self.update_failure('Güncelleme doğrulanamadı')
                elif self.manual_check:self.upcard.display(self.screen(),'v'+updater.CURRENT,'Güncelsiniz','Yeni bir kararlı sürüm bulunamadı.','Denetim tamamlandı',finish=True)
                self.manual_check=False
                self.updateinfo.setText(('Sürüm doğrulanamadı. Yeniden denenecek.' if err else ('Güncelleme hazır' if v else 'Yeni sürüm bulunamadı'))+' • '+stamp)
            elif kind in ('book','sample'):
                if v and v[0]!=self.selection_id:continue
                data=v[1] if v else None
                if kind=='book':
                    self.nextbook=now+(err or 6)
                    self.details.setbook(data)
                else:
                    self.nextsample=now+(err or min(60,901-time.time()%900))
                    self.details.sample=data;self.details.render_data()
            elif kind=='market':
                self.nextmarket=now+(err or int(self.interval.currentText()))
                if v:
                    try:self.lab.pulse(self.feed.lab_quotes,int(time.time()*1000))
                    except Exception:self.lab.error='Sanal fiyatlar işlenemedi.'
                    try:
                        waiting=self.order.get('symbol') if self.pair_status(now)[0]=='matched' else None
                        self.opportunities.pulse(v,self.feed.lab_quotes,int(time.time()*1000),waiting)
                    except Exception:self.opportunities.error='Fırsat verisi doğrulanamadı.'
                    try:self.quicklab.pulse(self.feed.lab_quotes,int(time.time()*1000))
                    except Exception:self.quicklab.error='Çıkış testi fiyatı işlenemedi.'
                    try:self.matched.pulse(self.feed.lab_quotes,int(time.time()*1000))
                    except Exception:self.matched.error='Filtre fiyatı işlenemedi.'
                self.mov=v or [];self.tick={x[0]:x for x in self.mov};self.orbit.data=self.mov;self.orbit.update()
                self.mstat.setText(('Son ölçüm  '+stamp+'    •    İşlem hızı tahmini') if v else 'Veri kesildi • Yeniden denenecek')
                self.net.setText('●  PİYASA CANLI' if v else '●  VERİ YOK');self.net.setStyleSheet('color:'+(A if v else R))
                self.filter();self.updateprice();self.orderdisplay()
                if self.radarwin:self.radarwin.render()
                if self.walletwin and self.walletwin.isVisible() and not self.walletwin.loading:self.walletwin.render()
                if self.mode.currentIndex()==4:self.paintstrategy()
                self.breadth.data=self.mov;self.breadth.update()
                for symbol,q in self.tickers.items():
                    q.tick=self.tick.get(symbol);q.update()
            elif kind=='traces':
                self.nexttrace=now+300
                for symbol,q in self.tickers.items():
                    q.points=(v or {}).get(symbol,[]);q.update()
            elif kind=='strategy':
                self.nextstrategy=now+(err or int(self.cadence.currentText()))
                self.strategy=v[1] if v else [];new={x[0] for x in self.strategy if x[5]=='İzle'}
                self.labcount=len(self.strategy)
                self.draw_gate(record=True)
                try:
                    self.lab.scan(C.ranked_signals(self.strategy),int(time.time()*1000))
                    if v:self.launch('replay',lambda rows=self.strategy:lab.replay(rows,C.analyse))
                except Exception:self.lab.error='Sanal tarama işlenemedi.'
                try:self.quicklab.observe(C.ranked_signals(self.strategy),int(time.time()*1000),C.market_gate(self.strategy))
                except Exception:
                    self.quicklab.pending=[]
                    self.quicklab.error='Çıkış testi sinyali işlenemedi.'
                try:self.matched.observe(C.ranked_signals(self.strategy),int(time.time()*1000),C.market_gate(self.strategy))
                except Exception:
                    self.matched.pending=[]
                    self.matched.error='Filtre taraması işlenemedi.'
                if v and not self.first and new-self.lastsignal and self.cfg.get('beep'):QApplication.beep()
                if v:self.lastsignal=new;self.first=False
                self.details.pool={x[0] for x in self.strategy} if v else None
                self.details.render_data()
                self.scnt.setText(f'{len(self.strategy)} çift    •    {len(new)} sinyal')
                self.scnt.setStyleSheet('color:'+(A if new else SUB)+';font-weight:600')
                self.sstat.setText('Kapanmış 15 dk mumlar    •    '+stamp if v else 'Strateji verisi yok • Yeniden denenecek')
                self.scanstamp=stamp if v else 'Veri kesildi';self.titleinfo()
                self.paintstrategy()
            elif kind=='chart':
                if v and v[:2]!=(self.selected,self.inter.currentText()):self.nextchart=0;continue
                self.nextchart=now+(err or int(self.interval.currentText()))
                self.chart.bars=v[2] if v else [];self.chart.msg='Grafik güncellenemedi';self.chart.update()
                self.info.setText('Güncel mum   •   Tekerlekle yakınlaştır   •   '+stamp if v else 'Veri alınamadı')
            elif kind in ('orders','history'):
                history=kind=='history'
                if v and v[0]!=self.refreshid:continue
                _,symbol,data,msg=v or (0,'',[],'Emirler alınamadı')
                count=len(data)
                if history:self.nextorders=now+(90 if msg else 30)
                else:
                    self.nextopen=now+(90 if msg else 15)
                    self.stophint=''
                    self.pairorders=[] if msg else data
                    self.pairseen=None if msg else now
                    self.draw_pair(now)
                    self.stopwatch.accept(None if msg else data,time.time())
                    self.stopstamp=0
                    state=sorted((r.get('symbol'),r.get('orderId'),r.get('executedQty')) for r in data)
                    if not msg and getattr(self,'orderstate',state)!=state:
                        self.period=self.summarydata=None;self.nextsummary=0;self.render_summary()
                    if not msg:self.orderstate=state
                    self.openstamp=now if not msg else 0
                    offline=not C.vault.exists() and not self.testmode
                    summary='API bağla' if offline else 'Emirler alınamadı' if msg else str(count)+' açık emir'
                    self.orderhint='   |   '+summary+'  '+stamp
                    self.titleinfo()
                    self.openbtn.setText('API bağlantısı kur   ›' if offline else summary+'   •   '+stamp+'   ›')
                    self.openbtn.setStyleSheet('color:'+(B if offline else R if msg else A if count else SUB))
                if history!=bool(self.ordermode.currentIndex()):continue
                self.ordersData=data
                note=('Son 50 emir • '+symbol) if symbol else 'Tüm pariteler'
                if not msg and not symbol and not count:note='Açık Spot emri bulunmuyor'
                self.orderStatus.setText(msg or (note+'   /   '+str(count)+' emir   •   '+stamp+('   /   Bağlı satışlar tek pozisyona ait olabilir.' if any(a.get('orderListId',-1)>=0 for a in self.ordersData) else '')))
                self.paintorders()
            elif kind=='legacy':
                self.old=True if err else v;self.guard()
            elif kind=='fill':
                try:self.alerts.receive(v)
                except Exception:self.foot.setText('İşlem bildirimi gösterilemedi.')
            elif kind=='probe':
                if v and v.startswith('Kontrol başarılı') and self.cfg.get('hide'):v='Kontrol başarılı • Tutarlar gizli'
                self.key.setEnabled(True);self.secret.setEnabled(True);self.testbtn.setEnabled(True);self.teststatus.setText(v or 'Bağlantı hatası')
                if v and v.startswith('Kontrol başarılı') and self.savekey.isChecked():self.reset_summary();self.key.clear();self.secret.clear()
                self.keystatus.setText('Şifreli kayıt bulundu' if C.vault.exists() else 'Kayıt bulunamadı');self.again();self.guard()
            elif kind=='retrywatch':
                self.recheck=now+60
            elif kind=='cycle':
                if self.cycle:self.cycle.accept(v,stamp,now)
            elif kind=='tradeerror':
                self.lastfailure='Bakiye yetersiz. Spot kilitlerini ve Earn aboneliğini kontrol edin.' if self.cfg.get('hide') and 'Bakiye yetersiz' in v else v
                self.notice.setText(self.lastfailure);self.foot.setText(self.lastfailure)
            elif kind=='trade':
                if 'gönderildi' in v:self.nextopen=0
                msg='Hesap doğrulandı. Sinyal bekleniyor.' if self.cfg.get('hide') and 'USDT serbest' in v else v
                self.notice.setText(msg);self.foot.setText('Oturum açık   •   Binance Spot')
                if self.recovering:self.titleinfo()
            elif kind=='done':
                if self.cycle:self.cycle.finish(bool(self.lastfailure),self.stop.is_set())
                if not self.lastfailure:self.foot.setText(self.notice.text())
                self.nextopen=self.nextsummary=0
                self.trading=False;self.recovering=False
                self.reset_pause()
                if self.loopmode.isChecked():
                    failure=self.lastfailure
                    self.loopmode.setChecked(False)
                    self.lastfailure=failure
                self.titleinfo();self.stack.widget(2).setEnabled(True);self.testbtn.setEnabled(True);self.guard()
        self.draw_cycle(now)
        self.clock.setText(time.strftime('%d.%m.%Y    %H:%M:%S'))
        self.updates(now)
        if self.retiring:return
        if self.recheck and now>=self.recheck and not self.trading and not self.child:
            self.recheck=0;self.restore()
        if now>=self.nextlegacy:
            self.nextlegacy=now+12;self.launch('legacy',C.legacy)
        if now>=self.nextlocal:
            self.draw_gate()
            self.nextlocal=now+4;previous=self.order;self.orderread();self.orderdisplay()
            if previous!=self.order:
                self.nextopen=self.nextsummary=0
                if self.order.get('symbol') and self.order.get('listClientOrderId')!=previous.get('listClientOrderId'):
                    self.choose(self.order['symbol'])
            if not self.trading and self.foot.text()=='Yükleniyor…':self.foot.setText('Piyasa verisi   /   Binance Spot')
            self.guard()
        if now>=self.stopstamp:
            self.stopstamp=now+2
            oldhint=self.stophint,self.pairhint
            self.draw_pair(now)
            try:self.show_stops()
            except Exception:
                self.stopline.setText('Stop mesafesi doğrulanamadı.')
                self.stopline.show()
                self.stophint=''
            if oldhint!=(self.stophint,self.pairhint):self.titleinfo()
        if self.openstamp and now-self.openstamp>40:
            self.openstamp=0;self.openbtn.setText('Emir verisi eski • Yenile')
            self.orderhint='   |   Emir verisi eski';self.titleinfo()
            if not self.ordermode.currentIndex():self.orderStatus.setText('Son yanıt eski. Binance üzerinden doğrulayın.')
        if self.details.stamp and now-self.details.stamp>20:self.details.setbook(None)
        if now<self.slow:
            self.net.setText('API sınırı • Bekliyor');return
        if now>=self.nextsummary and not self.testmode and C.vault.exists() and 'summary' not in self.busy:
            revision=getattr(self,'accountrev',0)
            self.launch('summary',lambda:(revision,pnl.report(self.started)))
        if self.period and now>=self.nextquote and 'summary' not in self.busy and not self.testmode:
            pairs={r['symbol'] for r in self.period[1] if r['active']}
            if pairs:
                self.launch('quote',lambda period=self.period:(period,{s:C.D(C.get('ticker/price',symbol=s)['price']) for s in pairs}))
        if now>=self.nextopen:self.queryorders()
        if now>=self.nextorders and self.ordermode.currentIndex() and self.stack.currentIndex()==3:self.queryorders(True)
        if not self.cfg.get('simple',False) and now>=self.nexttrace:
            symbols=tuple(self.tickers)
            self.launch('traces',lambda:{s:[float(b[4]) for b in C.get('klines',symbol=s,interval='1h',limit=25)] for s in symbols})
        if not self.cfg.get('simple',False) and self.stack.currentIndex()==0:
            symbol,rev=self.selected,self.selection_id
            if now>=self.nextbook:self.launch('book',lambda pair=symbol,r=rev:(r,insights.depth(pair)))
            if now>=self.nextsample:self.launch('sample',lambda pair=symbol,r=rev:(r,insights.sample(pair)))
        if now>=self.nextmarket:self.launch('market',self.feed.fetch)
        if now>=self.nextstrategy:self.launch('strategy',C.scan)
        if now>=self.nextchart:
            s=self.selected;tf=self.inter.currentText()
            self.launch('chart',lambda:(s,tf,C.get('klines',symbol=s,interval=tf,limit=120)))
    def closeEvent(self,e):
        if self.child and not self.retiring:e.ignore();return
        if self.installed and not self.exiting and not self.retiring:
            e.ignore();self.showMinimized()
            if self.tray:self.tray.showMessage(updater.BRAND,'Radar arka planda çalışıyor. Açmak için görev çubuğundaki simgeye tıklayın.')
            return
        if self.trading and not self.retiring and QMessageBox.question(self,'Oturum açık','Yeni alımlar ve takip duracak. Borsadaki emirler kalacak. Kapatılsın mı?')!=QMessageBox.Yes:
            e.ignore();return
        if self.installed and not self.retiring:
            self.draw_session()
            continuity.save(C.folder,self.started,int(time.time()*1000),self.snapshot)
        self.lab.save()
        self.matched.save()
        self.quicklab.save()
        self.opportunities.save()
        self.upcard.hide()
        if self.tray:self.tray.hide()
        self.alerts.clear();self.stop.set();e.accept()

class TradeBus:
    def __init__(self,b):self.b=b
    def put(self,data):
        if data[0] in ('fill','cycle'):self.b.put((data[0],data[1],0));return
        if data[0]!='done':self.b.put(('tradeerror' if data[0]=='error' else 'trade',data[1],0))
def friendly(e):
    if type(e)==ValueError and str(e).startswith(('Binance hata','Spot işlem','API ','Secret Key','İki alan','Çıkış','Önceki','Emir ')):return str(e)
    return 'Kontrol başarısız. Anahtar ve Binance emirlerini doğrulayın.'
def identify(keys):
    raw=C.lock.read_bytes()
    plan=json.loads(raw)
    sym=plan['symbol'];cid=plan['listClientOrderId']
    if not cid.startswith('AR') or not sym.endswith('USDT'):raise ValueError('Emir kaydını kontrol edin')
    response=C.signed(keys,'orderList',origClientOrderId=cid)
    if response['listClientOrderId']!=cid or response['symbol']!=sym:raise ValueError('Emir kimliği uyuşmuyor')
    ids=[r['orderId'] for r in response['orders']]
    if len(ids)!=3 or len(set(ids))!=3 or any(o.get('symbol')!=sym for o in response['orders']):
        raise ValueError('Emir kimlikleri uyuşmuyor')
    return raw,sym,ids

def preflight():
    if C.lock.exists():
        keys=C.load_keys(C.vault)
        raw,sym,ids=identify(keys)
        C.status(keys,(sym,ids))
        if C.lock.read_bytes()!=raw:raise ValueError('Emir kaydı değişti')

def resume(keys,bus,stop):
    raw,sym,ids=identify(keys)
    while not stop.is_set():
        state=C.status(keys,(sym,ids),TradeBus(bus).put)
        if state=='Açık':
            C.cycle_event(TradeBus(bus),'open',sym+' • Hedeften sonra yeni alım açılmayacak',45)
            bus.put(('trade',sym+' • İki satış açık. Yalnızca takip.',0))
            if stop.wait(45):return
        else:
            with C.transition:
                if not C.lock.exists() or C.lock.read_bytes()!=raw:raise ValueError('Emir kaydı değişti')
                C.log(sym+' '+state+' (doğrulandı)')
                C.lock.unlink()
            C.cycle_event(TradeBus(bus),state,sym+' • '+state)
            bus.put(('trade',sym+' • '+state+' • Oturum sona erdi.',0));return

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--supervise':
        continuity.supervise(int(sys.argv[2]));sys.exit()
    app=QApplication(sys.argv);app.setApplicationName(updater.BRAND);app.setStyle('Fusion');app.setFont(fnt(13));app.setStyleSheet(QSS)
    if '--wallet' in sys.argv:
        win=WalletWindow(None);win.show();win.fetch();sys.exit(app.exec())
    if '--report' in sys.argv:
        try:hidden=json.loads((C.folder/'ekran.json').read_text(encoding='utf8')).get('hide',False)
        except Exception:hidden=False
        win=ProfitReport(hidden=hidden);win.show();sys.exit(app.exec())
    mutex=QLockFile(str(C.folder/('test.lock' if '--test' in sys.argv else 'terminal.lock')))
    handoff=len(sys.argv)==3 and sys.argv[1]=='--handoff' and re.fullmatch('ready-[0-9a-f]{32}',sys.argv[2])
    if handoff:
        # Versions before 4.3 have no progress UI. Keep the preflight visible.
        startup=UpdateCard()
        startup.display(app.primaryScreen(),'v'+updater.CURRENT,'Güncelleme başlatılıyor','Açık emir kaydı denetleniyor. Önceki sürüm henüz kapanmadı.','4 / 5    •    Güvenli geçiş')
        result=queue.Queue()
        def validate():
            try:preflight();result.put('ok')
            except Exception as exc:result.put('−2015 • Binance erişimi reddedildi' if str(exc)=='Binance hata kodu -2015' else 'Emir kaydı doğrulanamadı')
        threading.Thread(target=validate,daemon=True).start()
        while result.empty():
            app.processEvents();time.sleep(.025)
        status=result.get()
        if status!='ok':
            startup.display(app.primaryScreen(),'v'+updater.CURRENT,status,'Önceki sürüm korundu. Binance bağlantısını ve açık emirleri kontrol edin.','Güncelleme bekliyor',finish=True,error=True)
            until=time.monotonic()+6
            while startup.isVisible() and time.monotonic()<until:
                app.processEvents();time.sleep(.03)
            sys.exit(2)
        try:(C.folder/sys.argv[2]).touch(exist_ok=False)
        except OSError:sys.exit(2)
        startup.hide()
    if not mutex.tryLock(75000 if handoff else 100):
        if handoff or '--background' in sys.argv:sys.exit(1)
        QMessageBox.information(None,updater.BRAND,'Bir terminal zaten açık. Görev çubuğundan mevcut pencereye geçin.');sys.exit()
    ico=QPixmap(48,48);ico.fill(QColor(BG));mark=Mark();mark.render(ico);app.setWindowIcon(QIcon(ico))
    win=Terminal()
    if '--test' in sys.argv:
        win.setAttribute(Qt.WA_DontShowOnScreen);win.resize(1670,872);win.show()
        def shot():
            win.grab().scaledToWidth(1350,Qt.SmoothTransformation).save('work/screen.png')
            for i in [1,2,0]:win.tab(i)
            win.resize(1250,720)
            QTimer.singleShot(500,small)
        def small():
            win.grab().scaledToWidth(1350,Qt.SmoothTransformation).save('work/small.png');app.quit()
        QTimer.singleShot(15000,shot)
    else:
        win.setup_tray()
        if win.tray:app.setQuitOnLastWindowClosed(False)
        if '--background' in sys.argv:win.showMinimized()
        else:win.showMaximized()
        if handoff:
            win.upcard.display(win.screen(),'v'+updater.CURRENT,'Güncelleme tamamlandı','Açık emir kaydı doğrulandı. Takip başlatılıyor.' if C.lock.exists() else 'Yeni sürüm çalışıyor. Yeni alım başlatılmadı.','5 / 5    •    Hazır',finish=True)
        if C.lock.exists():QTimer.singleShot(0,win.restore)
    app.exec()



