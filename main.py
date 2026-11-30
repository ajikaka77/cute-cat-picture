#!/usr/bin/env python3
"""Pure-stdlib procedural kitten illustration. Writes a 1024x1024 RGB PNG."""
import math, random, struct, zlib

W = H = 1024
TAU = math.pi * 2.0

def clamp(v): return 0.0 if v < 0 else 1.0 if v > 1 else v
def smooth(a, b, x):
    t = clamp((x-a)/(b-a)); return t*t*(3-2*t)
def mix(a, b, t):
    t = clamp(t); return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t)
def ellipse(x, y, cx, cy, rx, ry): return ((x-cx)/rx)**2 + ((y-cy)/ry)**2
def ring(d, radius, width): return 1.0-smooth(width*0.25, width, abs(d-radius))

def grid(n, seed):
    r = random.Random(seed); return [r.random() for _ in range(n*n)]
FUR, WOOL = grid(96, 17), grid(48, 29)
def noise(g, n, x, y):
    ix, iy = int(x)%n, int(y)%n; fx, fy = x-int(x), y-int(y)
    a=g[ix*n+iy]; b=g[((ix+1)%n)*n+iy]; c=g[ix*n+(iy+1)%n]; d=g[((ix+1)%n)*n+(iy+1)%n]
    return (a+(b-a)*fx)*(1-fy)+(c+(d-c)*fx)*fy
def fbm(g, n, x, y): return (noise(g,n,x,y)+.5*noise(g,n,x*2.4,y*2.4))/1.5

def png_chunk(kind, data):
    return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data)&0xffffffff)
def save_png(rows, path):
    raw = b''.join(b'\0'+bytes(row) for row in rows)
    out = b'\x89PNG\r\n\x1a\n'
    out += png_chunk(b'IHDR', struct.pack('>IIBBBBB', W,H,8,2,0,0,0))
    out += png_chunk(b'IDAT', zlib.compress(raw, 6)) + png_chunk(b'IEND', b'')
    with open(path, 'wb') as f: f.write(out)

def render():
    rows=[]
    for iy in range(H):
        y=iy/(H-1); row=[]
        for ix in range(W):
            x=ix/(W-1)
            # Deep warm brown theater gradient, with a broad golden pool behind the head.
            bg=mix((.235,.160,.155),(.150,.095,.095),smooth(0.0,.62,y))
            bg=mix(bg,(.070,.042,.045),smooth(.55,1.0,y))
            glow=max(0,1-math.hypot((x-.44)/.62,(y-.36)/.62))
            bg=mix(bg,(1.0,.76,.50),glow*.42)
            bg=mix(bg,(.035,.022,.028),(1-glow)*.16)
            # Soft, dim background bokeh.
            for bx,by,br,alpha in ((.10,.16,.052,.28),(.89,.20,.045,.25),(.18,.75,.07,.13),(.91,.73,.05,.18),(.70,.10,.025,.23)):
                q=math.hypot(x-bx,y-by)/br
                if q<1: bg=mix(bg,(1.0,.65,.34),(1-q*q)**2*alpha)
            # Head in a slight, friendly tilt.
            dx,dy=x-.50,y-.395; ang=.075; px=dx*math.cos(ang)-dy*math.sin(ang); py=dx*math.sin(ang)+dy*math.cos(ang)
            hr=math.hypot(px/.245,py/.218); head=smooth(1.015,.985,hr)
            c=bg
            # ears behind the face
            for s in (-1,1):
                em=smooth(1.03,.97,ellipse(px,py,s*.135,-.145,.070,.098))
                if em>0 and hr>.82:
                    inner=smooth(1.00,.94,ellipse(px,py,s*.135,-.148,.043,.064))
                    ear=mix((.86,.68,.61),(1.0,.88,.78),smooth(-1,.5,(py+.145)/.10))
                    ear=mix(ear,(.87,.36,.39),inner*.72); c=mix(c,ear,em*.8)
            if head>0:
                fur=fbm(FUR,96,x*88,y*88); light=clamp(.64-.55*px/.245-.38*py/.218)
                face=mix((.77,.64,.53),(1.0,.94,.84),light*.78); face=mix(face,(1,.89,.72),(.5-fur)*.07)
                rim=smooth(.84,1.02,hr)*clamp(-px/.245-py/.218)*.35; face=mix(face,(1,.71,.42),rim)
                # tabby forehead marks
                for sx,sw in ((-.09,.025),(-.03,.019),(.03,.019),(.09,.025)):
                    mark=(1-smooth(sw*.35,sw,abs(px-sx)))*smooth(-.19,-.10,-py)*smooth(-.01,.035,py)
                    face=mix(face,(.57,.36,.25),mark*.22)
                c=mix(c,face,head)
                # Closed happy arc eyes: two thick upward curves, like ∩ ∩.
                for s in (-1,1):
                    ex=px-s*.082; ey=py+.008
                    arc=abs(math.hypot(ex,ey+.005)-.041)
                    arc*=1.0+max(0.0,(ey+.005)/.052)*1.8
                    c=mix(c,(.20,.10,.095),smooth(.010,.003,arc)*smooth(-.10,-.005,-py)*smooth(.002,-.028,ey+.005)*.95)
                    cheek=1-smooth(.8,1.0,ellipse(px,py,s*.145,.052,.060,.032))
                    c=mix(c,(1.0,.43,.40),cheek*.35)
                # tiny nose and smiling mouth
                nd=1-smooth(.55,1.0,ellipse(px,py,0,.046,.022,.015)); c=mix(c,(.73,.25,.28),nd)
                for s in (-1,1):
                    md=abs(math.hypot(px-s*.009,py-.061)-.010)
                    c=mix(c,(.25,.11,.10),smooth(.004,.001,md)*smooth(.0,.018,py-.052)*.75)
            # blanket edge and chunky knit body
            edge=.605+.009*math.sin(x*TAU*3.2)+.003*math.sin(x*TAU*17)
            cover=smooth(edge-.006,edge+.003,y)
            if cover>0:
                rel=y-edge; weave=.5+.5*math.sin(x*TAU*25+math.sin(y*TAU*6)*.7); twist=.5+.5*math.sin(y*TAU*54+x*8)
                blanket=mix((.76,.29,.23),(.38,.105,.12),smooth(.02,.38,rel)*.65)
                blanket=mix(blanket,(1.0,.55,.34),weave*.20*(1-smooth(.04,.3,rel)))
                blanket=mix(blanket,(.25,.06,.07),(fbm(WOOL,48,x*52,y*150)-.5)*.22)
                blanket=mix(blanket,(.97,.43,.28),smooth(.01,.12,rel)*twist*.10)
                # Repeating raised yarn ribs give the blanket a knitted, tactile edge.
                rib=abs(math.sin(x*TAU*18.0+rel*9.0))
                blanket=mix(blanket,(1.0,.60,.40),rib*.075*(1-smooth(.08,.34,rel)))
                # warm fold highlight along the top lip
                blanket=mix(blanket,(1.0,.68,.43),smooth(.0,.018,edge-y)*(.25+.2*math.sin(x*TAU*9)))
                c=mix(c,blanket,cover)
            # Short, fine, gently curved semi-transparent whiskers.
            if head>0:
                for s in (-1,1):
                    for off in (-.018,.003,.024):
                        x0=s*.026; y0=.071+off; x1=s*(.145+abs(off)*.8); y1=.062+off*2.0
                        vx,vy=x1-x0,y1-y0; u=clamp(((px-x0)*vx+(py-y0)*vy)/(vx*vx+vy*vy))
                        curve=math.sin(u*math.pi)*s*.010
                        dist=math.hypot(px-(x0+u*vx),py-(y0+u*vy+curve))
                        c=mix(c,(.52,.34,.28),smooth(.0025,.0005,dist)*head*.34)
            row.extend((int(clamp(c[0])*255),int(clamp(c[1])*255),int(clamp(c[2])*255)))
        rows.append(row)
    return rows

if __name__ == '__main__':
    target='/output/entry.png'; save_png(render(),target); print(target)
