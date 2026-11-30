#!/usr/bin/env python3
"""Kitten tucked in a chunky knit blanket -- procedural renderer v5.
Pure math; PIL only for dev previews."""
import sys, math, random, time

W = H = 1024
TAU = 2*math.pi

BG_TOP   = (0.235, 0.160, 0.155)
BG_MID   = (0.150, 0.095, 0.095)
BG_BOT   = (0.070, 0.042, 0.045)
GLOW     = (1.000, 0.760, 0.500)
BLANKET  = (0.760, 0.330, 0.250)
BLANKET_L= (0.990, 0.640, 0.430)
BLANKET_D= (0.400, 0.130, 0.115)
CREAM    = (0.965, 0.900, 0.800)
CREAM_D  = (0.780, 0.620, 0.490)
CREAM_L  = (1.000, 0.975, 0.930)
EAR_IN   = (0.900, 0.520, 0.520)
LINE     = (0.320, 0.210, 0.190)
NOSE     = (0.830, 0.400, 0.400)
CHEEK    = (0.975, 0.570, 0.510)
TABBY    = (0.790, 0.550, 0.370)

def clamp(v, a=0.0, b=1.0): return a if v < a else (b if v > b else v)
def mix(a, b, t): return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t)
def sstep(e0, e1, x):
    t = clamp((x-e0)/(e1-e0)); return t*t*(3-2*t)

def noise_grid(n, seed):
    r = random.Random(seed)
    return [r.random() for _ in range(n*n)]

G_FUR  = noise_grid(128, 11)
G_WOOL = noise_grid(64, 22)

def vnoise(g, n, x, y):
    x0 = int(x); y0 = int(y)
    tx = x-x0; ty = y-y0
    x0 = x0 % n; y0 = y0 % n
    x1 = (x0+1) % n; y1 = (y0+1) % n
    a = g[x0*n+y0]; b = g[x1*n+y0]
    c = g[x0*n+y1]; d = g[x1*n+y1]
    ab = a+(b-a)*tx; cd = c+(d-c)*tx
    return ab+(cd-ab)*ty

def fbm(g, n, x, y):
    s = vnoise(g, n, x, y)
    s += 0.5*vnoise(g, n, x*2.3, y*2.3)
    return s/1.5

HCX, HCY = 0.500, 0.400
HRX, HRY = 0.245, 0.222
TILT = -0.075
BL_Y = 0.605
BL_AMP = 0.008
CT, ST = math.cos(-TILT), math.sin(-TILT)

def bl_edge(x):
    return (BL_Y + BL_AMP*math.sin(x*3.5*TAU+0.4)
                 + BL_AMP*0.5*math.sin(x*7.1*TAU+1.9)
                 + 0.003*math.sin(x*26.0*TAU))

def head_local(x, y):
    dx = x-HCX; dy = y-HCY
    return dx*CT-dy*ST, dx*ST+dy*CT

def head_cov(px, py):
    a = math.atan2(py, px)
    r = (1.0 + 0.030*math.cos(3*a+0.6) + 0.020*math.cos(2*a-1.1))
    d = (px*px+py*py)**0.5
    if py > 0: r *= 1.0-0.06*(py/HRX)
    hr = d/(HRX*r)
    return sstep(1.015, 0.985, hr), hr

def ear_val(px, py, ecx, ecy, ru, rv, k):
    eu = (px-ecx)/ru
    ev = (py-ecy)/rv
    return eu*eu+ev*ev+k*ev-1.0

def ear_cov(px, py, ecx, ecy, ru, rv, k):
    v = ear_val(px, py, ecx, ecy, ru, rv, k)
    m = sstep(0.015, -0.015, v)
    return m*sstep(0.10, 0.0, (py-ecy)/rv)   # fade base so cut hides in head

BOKEH = [(0.105, 0.170, 0.050, 0.42), (0.885, 0.215, 0.042, 0.36),
         (0.175, 0.760, 0.070, 0.20), (0.905, 0.735, 0.055, 0.24),
         (0.320, 0.085, 0.028, 0.30), (0.700, 0.110, 0.022, 0.34),
         (0.055, 0.470, 0.030, 0.16), (0.955, 0.470, 0.026, 0.18)]

PW_CX, PW_CY, PW_W, PW_H = 0.625, 0.585, 0.058, 0.042

def render(pix):
    t0 = time.time()
    edges = [bl_edge(x/(W-1)) for x in range(W)]
    for yi in range(H):
        y = yi/(H-1)
        row = mix(BG_TOP, BG_MID, sstep(0.0, 0.62, y))
        row = mix(row, BG_BOT, sstep(0.55, 1.0, y))
        for xi in range(W):
            x = xi/(W-1)
            dxg = (x-0.44)/0.62; dyg = (y-0.36)/0.62
            gl = 1.0-sstep(0.0, 1.0, (dxg*dxg+dyg*dyg)**0.5)
            c = mix(row, GLOW, gl*0.42)
            for bx, by, br, ba in BOKEH:
                ddx = (x-bx)/br; ddy = (y-by)/br
                d2 = ddx*ddx+ddy*ddy
                if d2 < 1.0:
                    c = mix(c, GLOW, clamp(1.0-d2)*ba*0.5)
            c = mix(c, (0.035, 0.022, 0.028), (1.0-gl)*0.16)

            px, py = head_local(x, y)
            cov, hr = head_cov(px, py)

            # ------- ears (behind head) -------
            for sgn in (-1, 1):
                ecx = sgn*0.132
                ecy = -0.150
                em = ear_cov(px, py, ecx, ecy, 0.062, 0.092, 0.95)
                if em > 0.0 and hr > 0.86:
                    ev = (py-ecy)/0.098
                    eb = mix(CREAM_L, CREAM_D, sstep(-1.1, 0.3, ev)*0.55)
                    ei = ear_val(px, py, ecx, ecy+0.014, 0.040, 0.056, 0.95)
                    if ei < 0.02:
                        eb = mix(eb, EAR_IN, sstep(0.02, -0.02, ei)*0.9)
                    eb = mix(eb, CREAM_L, clamp(0.5-(px-ecx)/0.070)*0.12)
                    eb = mix(eb, (1.0, 0.83, 0.60), sstep(0.85, 1.02, hr)*0.25)
                    c = mix(c, eb, em)

            # ------- head -------
            if cov > 0.0:
                nx, ny = px/HRX, py/HRY
                fur = fbm(G_FUR, 128, x*95.0, y*95.0)
                base = mix(CREAM, CREAM_D, (fur-0.45)*0.55)
                nl = clamp(math.sqrt(clamp(1.0-min(nx*nx+ny*ny, 0.98)))+0.05)
                diff = clamp(-0.52*nx-0.60*ny+0.60*nl+0.30)
                base = mix(CREAM_D, CREAM_L, sstep(0.02, 0.95, diff)*0.62)
                base = mix(base, (0.96, 0.90, 0.80), 0.35)
                rim = sstep(0.88, 1.00, hr)*clamp(-nx*0.7-ny*0.7)
                base = mix(base, (1.0, 0.83, 0.60), rim*0.7)
                ao = sstep(0.78, 1.05, hr)
                base = mix(base, CREAM_D, ao*0.22)
                # subtle warm bounce on cheeks
                wk = sstep(0.45, 0.9, hr)*sstep(-0.3, 0.3, py)
                base = mix(base, (0.94, 0.82, 0.72), wk*0.15)
                # forehead stripes
                if py < -0.03:
                    for sx, sw in ((-0.085, 0.028), (-0.028, 0.022), (0.028, 0.022), (0.085, 0.028)):
                        w = 1.0-sstep(sw*0.4, sw, abs(px-sx))
                        w *= sstep(-0.20, -0.09, py)*(1.0-sstep(-0.05, -0.02, py))
                        base = mix(base, TABBY, w*0.16)
                c = mix(c, base, cov)
                # ---- closed happy eyes: thick ∩ arcs ----
                for sgn in (-1, 1):
                    ecx2 = px-sgn*0.080
                    ecy2 = py+0.016
                    d = (ecx2*ecx2+ecy2*ecy2)**0.5
                    ad = abs(d-0.037)
                    if ad < 0.014 and py < -0.014:
                        w = 1.0-sstep(0.006, 0.013, ad)
                        c = mix(c, LINE, w*0.95)
                # ---- blush ----
                for sgn in (-1, 1):
                    bd = ((px-sgn*0.148)/0.054)**2+((py-0.048)/0.030)**2-1.0
                    if bd < 0.0:
                        c = mix(c, CHEEK, (1.0-sstep(-0.45, 0.0, bd))*0.5)
                # ---- nose ----
                nd = (px/0.021)**2+((py-0.044)/0.015)**2-1.0
                if nd < 0.0:
                    nm = 1.0-sstep(-0.4, 0.0, nd)
                    c = mix(c, NOSE, nm)
                    sp = ((px+0.005)/0.006)**2+((py-0.040)/0.004)**2-1.0
                    if sp < 0:
                        c = mix(c, (1, 0.95, 0.92), 0.5)
                # ---- mouth ω ----
                my = py-0.056
                if -0.006 < my < 0.022:
                    for sgn in (-1, 1):
                        mcx = px-sgn*0.0085
                        mdd = abs((mcx*mcx+(my-0.010)*(my-0.010))**0.5-0.009)
                        if mdd < 0.004 and my > 0.010:
                            c = mix(c, LINE, (1.0-sstep(0.0015, 0.004, mdd))*0.85)

            # ------- blanket (covers chin) -------
            edge = edges[xi]
            if y > edge-0.006:
                rel = y-edge
                col = math.sin(x*24.0*TAU)*0.5+0.5
                col2 = math.sin(x*24.0*TAU+math.sin(y*6.0*TAU)*0.6)*0.5+0.5
                zig = math.sin(y*52.0*TAU+col*3.6)*0.5+0.5
                knit = vnoise(G_WOOL, 64, x*55.0, y*170.0)
                if rel < 0.026:
                    base = mix(BLANKET_L, BLANKET, sstep(0.0, 0.026, rel))
                    base = mix(base, BLANKET_L, 0.35*col*(1-rel/0.026))
                else:
                    base = mix(BLANKET, BLANKET_D, sstep(0.03, 0.40, rel)*0.5)
                    base = mix(base, (0.93, 0.56, 0.39), (zig*0.5+col2*0.5)*0.16*(1-sstep(0.05, 0.30, rel)))
                base = mix(base, (0.55, 0.22, 0.18), (knit-0.5)*0.30)
                fold = math.sin(x*4.5*TAU*0.12+rel*2.2)*0.5+0.5
                base = mix(base, BLANKET_D, fold*0.14*sstep(0.04, 0.30, rel))
                base = mix(base, BLANKET_L, clamp((0.55-x)*1.1)*sstep(0.05, 0.02, rel)*0.45)
                if hr < 1.45:
                    sh = (1.0-sstep(0.6, 1.4, hr))*sstep(edge, edge+0.12, y)
                    base = mix(base, BLANKET_D, sh*0.5)
                covb = sstep(edge-0.006, edge+0.0012, y)
                c = mix(c, base, covb)


            pix.append(c)
    print('render %.1fs' % (time.time()-t0))

def save(pix, path):
    from PIL import Image
    img = Image.new('RGB', (W, H))
    p = img.load()
    for i in range(W*H):
        cc = pix[i]
        p[i % W, i//W] = (int(clamp(cc[0])*255), int(clamp(cc[1])*255), int(clamp(cc[2])*255))
    img.save(path)
    print('saved', path)

if __name__ == '__main__':
    pix = []
    render(pix)
    save(pix, sys.argv[1] if len(sys.argv) > 1 else '/tmp/catproto/v5.png')
