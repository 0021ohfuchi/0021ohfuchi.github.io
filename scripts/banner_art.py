# トップページのバナー（banner.js）で動かすドット絵を banner/ に層ごとに書き出す。絵はすべてこのサイト用に描いたもの
import math, random
import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','banner','')
class C:
    def __init__(s,w,h): s.w,s.h=w,h; s.g=[[None]*w for _ in range(h)]
    def p(s,x,y,c):
        if 0<=y<s.h: s.g[y][x%s.w]=c
    def r(s,x,y,w,h,c):
        for j in range(h):
            for i in range(w): s.p(x+i,y+j,c)
    def art(s,rows,x,y,pal):
        for j,l in enumerate(rows):
            for i,ch in enumerate(l):
                if ch in pal: s.p(x+i,y+j,pal[ch])
    def save(s,name,px,bg=''):
        by={}
        for y,l in enumerate(s.g):
            i=0
            while i<s.w:
                c=l[i]
                if c is None: i+=1; continue
                k=i
                while k<s.w and l[k]==c: k+=1
                by.setdefault(c,[]).append(f'M{i} {y}h{k-i}v1h-{k-i}z'); i=k
        b=''.join(f"<path fill='{c}' d='{''.join(d)}'/>" for c,d in by.items())
        open(OUT+name,'w').write(f"<svg xmlns='http://www.w3.org/2000/svg' width='{s.w*px}' height='{s.h*px}' viewBox='0 0 {s.w} {s.h}' shape-rendering='crispEdges'>{bg}{b}</svg>\n")
def hills(c,base,amp,waves,col,top=None,ph=0):
    for x in range(c.w):
        y=base-round(sum(a*math.sin(2*math.pi*n*x/c.w+p+ph) for n,a,p in waves)*amp)
        for j in range(y,c.h): c.p(x,j,col)
        if top: c.p(x,y,top); c.p(x,y+1,top)
def mountain(c,x,base,h,col,snow,shade):
    for j in range(h):
        w=j; 
        for i in range(-w,w+1): c.p(x+i,base-h+j,shade if i>w*.25 else col)
        if j<h*.32:
            for i in range(-w,w+1):
                if j<h*.24 or (i+j)%3: c.p(x+i,base-h+j,snow)
CASTLE=["r.....r.....r","rr....rr....rr","p.....p.....p","s.s..sss..s.s","sss..sss..sss","sws..sws..sws","sss.sssss.sss","sssssssssssss","sssssswssssss","swssssssssswss"[:13],"sssssdddsssss","sssssdddsssss","sssssdddsssss"]
TREE=["..gg..",".gGGg.","gGGGGg","gGGGGg",".gGGg.","..tt..","..tt.."]
PINE=["...g...","..gGg..","..gGg..",".gGGGg.",".gGGGg.","gGGGGGg","...t...","...t..."]
MILL=["b...b....",".b.b.....","..x......",".bhb.....","bhhhb....",".hhh.....",".hwh.....",".hhh.....",".hdh....."]
HOUSE=["...rr...","..rrrr..",".rrrrrr.","rrrrrrrr",".hhhhhh.",".hwhhdh.",".hhhhdh."]
FLAG=["ff.","fff","ff.","s..","s..","s..","s.."]
SHRUB=[".gGg.","gGGGg","gGGGg"]
def cloud(c,x,y,k,col,sh):
    for dy,(a,b) in enumerate([(3,7),(2,9),(0,11),(0,12)]): c.r(x+a*k//1,y+dy*k,(b-a)*k,k,col if dy<3 else sh)

def layers(name,P):
    G=40
    c=C(320,46) # 山（いちばん遠い）
    for x,h in ((22,26),(58,19),(150,24),(188,30),(262,22),(300,17)): mountain(c,x,G,h,P['m'],P['snow'],P['ms'])
    c.save(name+'-far.svg',6)
    c=C(320,46) # 奥の丘・城・風車（旗と羽根は banner.js が描く）
    hills(c,30,1,[(3,3,0),(7,1.4,1)],P['h1'],P['h1t'])
    c.art(CASTLE,182,17,{'p':P['pole'],'s':P['stone'],'w':P['win'],'d':P['door']})
    c.art(MILL,96,20,{'h':P['wall'],'w':P['win'],'d':P['door']}); c.p(98,22,P['wall'])
    c.save(name+'-mid.svg',6)
    c=C(320,46) # 手前の丘・木・家・地面（旗は banner.js が描く）
    hills(c,35,1,[(4,2,2),(9,1.2,0)],P['h2'],P['h2t'])
    random.seed(7)
    for x in (6,16,44,70,120,130,166,214,226,250,290,308): c.art(random.choice([TREE,PINE]),x,G-8+random.choice([0,1]),{'g':P['tr'],'G':P['trl'],'t':P['trunk']})
    c.art(HOUSE,142,G-7,{'r':P['roof'],'h':P['wall'],'w':P['win'],'d':P['door']}); c.art(HOUSE,30,G-7,{'r':P['roof2'],'h':P['wall'],'w':P['win'],'d':P['door']})
    c.art(FLAG,238,G-7,{'s':P['pole']})
    for y in range(3): c.p(238,G-7+y,P['pole'])
    for x in (58,108,176,268,282): c.art(SHRUB,x,G-3,{'g':P['tr'],'G':P['h2t']})
    c.r(0,G,320,2,P['g1']); c.r(0,G+2,320,4,P['g2'])
    for x in range(0,320,8): c.r(x+1,G+2,3,1,P['g1']); c.r(x+(4 if x%16 else 0),G+4,2,1,P['g3'])
    for x in range(3,320,29): c.p(x,G-1,'#ff7aa8'); c.p(x+11,G-1,'#ffd21f')
    c.save(name+'-near.svg',6)
DAY=dict(m='#8db9e8',ms='#78a7dc',snow='#f4fbff',h1='#8fd3a0',h1t='#a9e2b3',h2='#5fbf6b',h2t='#8bdb86',roof='#e0574f',roof2='#4b7fd1',pole='#6b5a4a',stone='#d9d4e6',win='#4a5a86',door='#7a4a2b',wall='#fff1d6',tr='#2f8f4e',trl='#46ad5c',trunk='#8a5a34',g1='#4fb84a',g2='#b9743c',g3='#8c5226')
NIGHT=dict(m='#222b5c',ms='#1b234d',snow='#5a68ab',h1='#1d2a57',h1t='#2a3a70',h2='#1a3350',h2t='#28506a',roof='#7a3558',roof2='#34478f',pole='#4a4f7d',stone='#3f477c',win='#ffd86b',door='#ffb84a',wall='#4a5188',tr='#143044',trl='#1d4257',trunk='#33304f',g1='#2f6f86',g2='#2a3264',g3='#1b2148')
layers('day',DAY); layers('night',NIGHT)
print({k:(DAY[k],NIGHT[k]) for k in ('roof','pole')})
# 空: 雲（ゆっくり流れる）・星
c=C(240,34); cloud(c,8,4,1,'#ffffff','#dff1ff'); cloud(c,70,18,1,'#ffffff','#dff1ff'); cloud(c,118,2,2,'#ffffff','#dff1ff'); cloud(c,190,20,1,'#ffffff','#dff1ff'); c.save('clouds.svg',4)
random.seed(4); c=C(240,60)
for _ in range(90): c.p(random.randrange(240),random.randrange(60),random.choice(['#fff6c8','#c9d4ff','#8f9bd6','#6f7ab8']))
for x,y in ((20,12),(88,30),(150,8),(214,40)):
    for a,b in ((0,0),(1,0),(-1,0),(0,1),(0,-1)): c.p(x+a,y+b,'#fff6c8')
c.save('stars.svg',2)
for n,a,b,cr in (('sun','#fff3b0','#ffd84a',0),('moon','#fff8d8','#e8dca0',1)):
    c=C(18,18)
    for y in range(18):
        for x in range(18):
            d=math.hypot(x-8.5,y-8.5)
            if d<8.6 and not(cr and math.hypot(x-12.5,y-6)<6.6): c.p(x,y,b if d>6.8 else a)
    c.save(n+'.svg',3)
# 走る冒険者（2コマ）。帽子とマントの、このサイトだけのキャラクター
A=["...hhhh...","..hhhhhh..",".yyyyyyyy.","..kssks...","..ssssss..",".ccbbbb...","cccbbbbs..","ccsbbbb...",".c.bbbb...","..pp.pp...",".pp...pp..",".kk...kk.."]
B=A[:9]+["...ppp....","...ppp....","...kkk...."]
c=C(20,12); pal=dict(h='#5b4bd6',y='#ffd21f',k='#241a3a',s='#ffd9b0',c='#e0574f',b='#2f9fb8',p='#4a3a6a')
c.art(A,0,0,pal); c.art(B,10,0,pal); c.save('hero.svg',3)
# ページの背景: まばらな雲（昼）と、暗めの星（夜）。文字のじゃまをしないように、色の差を小さくしてある
c=C(300,130)
for x,y,k in ((14,8,2),(120,26,1),(206,4,1),(236,58,2),(78,70,1),(150,96,2),(24,112,1)): cloud(c,x,y,k,'#f8fdff','#dbeffb')
c.save('page-clouds.svg',4)
random.seed(12); c=C(300,200)
for _ in range(46): c.p(random.randrange(300),random.randrange(200),random.choice(['#3a4580','#4b5796','#5d68a6']))
for x,y in ((34,40),(180,22),(262,96),(96,128),(214,170)):
    for a,b in ((0,0),(1,0),(-1,0),(0,1),(0,-1)): c.p(x+a,y+b,'#5d68a6')
c.save('page-stars.svg',3)
