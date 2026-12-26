import math, sys, os
import numpy as np
from PIL import Image, ImageFilter

SKIN = os.environ.get('SKIN_PATH', 'C:/Users/82954/AppData/Local/Temp/skin_LOU0122.png')
OUT  = sys.argv[1] if len(sys.argv) > 1 else 'C:/Users/82954/AppData/Local/Temp/mc_head_glasses.png'
YAW  = float(sys.argv[2]) if len(sys.argv) > 2 else -26.0
PITCH= float(sys.argv[3]) if len(sys.argv) > 3 else 16.0
DEPTH_PX = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
SIZE = 1200

skin = Image.open(SKIN).convert('RGBA')

def comp(base, hat):
    return np.array(Image.alpha_composite(skin.crop(base), skin.crop(hat)))

T = {
 'top':    comp((8,0,16,8),   (40,0,48,8)),
 'bottom': comp((16,0,24,8),  (48,0,56,8)),
 'right':  comp((0,8,8,16),   (32,8,40,16)),
 'front':  comp((8,8,16,16),  (40,8,48,16)),
 'left':   comp((16,8,24,16), (48,8,56,16)),
 'back':   comp((24,8,32,16), (56,8,64,16)),
}
H = {
 'top':    np.array(skin.crop((40,0,48,8))),
 'bottom': np.array(skin.crop((48,0,56,8))),
 'right':  np.array(skin.crop((32,8,40,16))),
 'front':  np.array(skin.crop((40,8,48,16))),
 'left':   np.array(skin.crop((48,8,56,16))),
 'back':   np.array(skin.crop((56,8,64,16))),
}
BASEFRONT = np.array(skin.crop((8,8,16,16)))

FACES = {
 'front':  ([(-.5,.5,.5),(.5,.5,.5),(.5,-.5,.5),(-.5,-.5,.5)], (0,0,1), 0.96),
 'back':   ([(.5,.5,-.5),(-.5,.5,-.5),(-.5,-.5,-.5),(.5,-.5,-.5)], (0,0,-1), 0.78),
 'right':  ([(.5,.5,.5),(.5,.5,-.5),(.5,-.5,-.5),(.5,-.5,.5)], (1,0,0), 0.84),
 'left':   ([(-.5,.5,-.5),(-.5,.5,.5),(-.5,-.5,.5),(-.5,-.5,-.5)], (-1,0,0), 0.74),
 'top':    ([(-.5,.5,-.5),(.5,.5,-.5),(.5,.5,.5),(-.5,.5,.5)], (0,1,0), 1.0),
 'bottom': ([(-.5,-.5,.5),(.5,-.5,.5),(.5,-.5,-.5),(-.5,-.5,-.5)], (0,-1,0), 0.55),
}

def rot(yaw, pitch):
    ya, pa = math.radians(yaw), math.radians(pitch)
    Ry = np.array([[math.cos(ya),0,math.sin(ya)],[0,1,0],[-math.sin(ya),0,math.cos(ya)]])
    Rx = np.array([[1,0,0],[0,math.cos(pa),-math.sin(pa)],[0,math.sin(pa),math.cos(pa)]])
    return Rx @ Ry

R = rot(YAW, PITCH)
SCALE = SIZE * 0.39
CX = SIZE/2
CY = SIZE/2 - SIZE*0.04

canvas_rgb = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
canvas_a   = np.zeros((SIZE, SIZE), dtype=np.float32)

def project(p):
    x, y, z = p
    return CX + x*SCALE, CY - y*SCALE

def composite(x0, x1, y0, y1, rgb, a):
    c = canvas_rgb[y0:y1+1, x0:x1+1]
    ca = canvas_a[y0:y1+1, x0:x1+1]
    out_a = a + ca*(1-a)
    out_rgb = np.where(out_a[..., None] > 1e-6,
                       (rgb*a[..., None] + c*ca[..., None]*(1-a[..., None])) / np.maximum(out_a[..., None], 1e-6),
                       c)
    canvas_rgb[y0:y1+1, x0:x1+1] = out_rgb
    canvas_a[y0:y1+1, x0:x1+1] = out_a

def draw_quad(p0, p1, p3, shade, color=None, texmap=None, name=None):
    ax, ay = p1[0]-p0[0], p1[1]-p0[1]
    bx, by = p3[0]-p0[0], p3[1]-p0[1]
    det = ax*by - ay*bx
    if abs(det) < 1e-6: return
    xs = [p0[0], p1[0], p0[0]+ax+bx, p3[0]]
    ys = [p0[1], p1[1], p0[1]+ay+by, p3[1]]
    x0 = int(max(0, math.floor(min(xs)))); x1 = int(min(SIZE-1, math.ceil(max(xs))))
    y0 = int(max(0, math.floor(min(ys)))); y1 = int(min(SIZE-1, math.ceil(max(ys))))
    if x1 < x0 or y1 < y0: return
    yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
    dx = xx - p0[0]; dy = yy - p0[1]
    u = ( dx*by - dy*bx) / det
    v = (-dx*ay + dy*ax) / det
    m = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    if not m.any(): return
    if texmap is not None:
        t = texmap[name]
        ti = np.clip((u*8).astype(int), 0, 7); tj = np.clip((v*8).astype(int), 0, 7)
        rgba = t[tj, ti].astype(np.float32)
        a = np.where(m, rgba[..., 3]/255.0, 0.0)
        rgb = rgba[..., :3]*shade
    else:
        a = np.where(m, 1.0, 0.0)
        cc = np.array(color, dtype=np.float32)
        if cc.max() < 40 and shade > 0.98:   # 纯黑框的受光面提亮，凸起才看得见
            rgb = np.empty(u.shape+(3,), dtype=np.float32); rgb[:] = np.minimum(255, cc*shade + 46)
        elif cc.max() < 40 and shade > 0.70:
            rgb = np.empty(u.shape+(3,), dtype=np.float32); rgb[:] = np.minimum(255, cc*shade + 22)
        else:
            rgb = np.empty(u.shape+(3,), dtype=np.float32); rgb[:] = cc*shade
    composite(x0, x1, y0, y1, rgb, a)

def draw_cube(texmap, grow=1.0, skip=()):
    for name, (verts, normal, shade) in FACES.items():
        if name in skip: continue
        n = R @ np.array(normal, dtype=float)
        if n[2] <= 0.02: continue
        pts = [project(R @ (np.array(v, dtype=float)*grow)) for v in verts]
        draw_quad(pts[0], pts[1], pts[3], shade, texmap=texmap, name=name)

def draw_box(x0,x1,y0,y1,z0,z1, color):
    faces = [
      ([(x0,y1,z1),(x1,y1,z1),(x1,y0,z1),(x0,y0,z1)], (0,0,1), 0.98),
      ([(x1,y1,z1),(x1,y1,z0),(x1,y0,z0),(x1,y0,z1)], (1,0,0), 0.88),
      ([(x0,y1,z0),(x0,y1,z1),(x0,y0,z1),(x0,y0,z0)], (-1,0,0), 0.76),
      ([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)], (0,1,0), 1.0),
      ([(x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0)], (0,-1,0), 0.60),
    ]
    for verts, normal, shade in faces:
        n = R @ np.array(normal, dtype=float)
        if n[2] <= 0.02: continue
        pts = [project(R @ np.array(v, dtype=float)) for v in verts]
        draw_quad(pts[0], pts[1], pts[3], shade, color=color)

draw_cube(T)                 # 头（基础+帽子合成）
draw_cube(H, grow=1.06, skip=('front',))      # 帽子层外扩 6%（front 面留给眼镜凸起）

# ── 眼镜框：帽子层 front 面像素（黑色），向外凸 DEPTH_PX 像素 ──
D = DEPTH_PX / 8.0
HF = H['front']          # 8x8 RGBA
for r in range(8):
    for c in range(8):
        if HF[r, c, 3] < 128: continue
        col = tuple(int(v) for v in HF[r, c, :3])
        bx0 = -0.5 + c/8.0; bx1 = -0.5 + (c+1)/8.0
        by1 = 0.5 - r/8.0;  by0 = 0.5 - (r+1)/8.0
        draw_box(bx0, bx1, by0, by1, 0.5, 0.5+D, col)

rgb = np.clip(canvas_rgb, 0, 255).astype(np.uint8)
alpha = np.clip(canvas_a*255, 0, 255).astype(np.uint8)
head = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')

a_img = Image.fromarray(alpha, 'L')
sh_wide = a_img.filter(ImageFilter.GaussianBlur(SIZE*0.038))
sh_tight = a_img.filter(ImageFilter.GaussianBlur(SIZE*0.014))
S1 = Image.new('L', (SIZE, SIZE), 0); S1.paste(sh_wide, (int(SIZE*0.020), int(SIZE*0.075)))
S2 = Image.new('L', (SIZE, SIZE), 0); S2.paste(sh_tight, (int(SIZE*0.010), int(SIZE*0.040)))
a1 = np.asarray(S1).astype(float)/255.0*0.30
a2 = np.asarray(S2).astype(float)/255.0*0.34
sh_a = 1 - (1-a1)*(1-a2)
sh = Image.fromarray((sh_a*255).astype('uint8'), 'L')
shadow_rgba = Image.new('RGBA', (SIZE, SIZE), (52, 38, 74, 0))
shadow_rgba.putalpha(sh)

out = Image.alpha_composite(shadow_rgba, head).convert('RGBA')
bbox = out.getbbox(); pad = int(SIZE*0.02)
bbox = (max(0,bbox[0]-pad), max(0,bbox[1]-pad), min(SIZE,bbox[2]+pad), min(SIZE,bbox[3]+pad))
out = out.crop(bbox)
Image.alpha_composite(Image.new('RGBA', out.size, (255,255,255,255)), out).convert('RGB').save(OUT.replace('.png','_preview.png'))
out.save(OUT)
print('saved', OUT, out.size)
