import math, sys, os
import numpy as np
from PIL import Image, ImageFilter

SKIN = os.environ.get('SKIN_PATH', 'C:/Users/82954/AppData/Local/Temp/skin_LOU0122.png')
OUT  = sys.argv[1] if len(sys.argv) > 1 else 'C:/Users/82954/AppData/Local/Temp/mc_head_3d.png'
YAW  = float(sys.argv[2]) if len(sys.argv) > 2 else -26.0
PITCH= float(sys.argv[3]) if len(sys.argv) > 3 else 16.0
SIZE = 1200

skin = Image.open(SKIN).convert('RGBA')

def tex(box, hatbox):
    b = skin.crop(box)
    h = skin.crop(hatbox)
    out = Image.alpha_composite(b, h)
    return np.array(out)  # 8x8x4

T = {
 'top':    tex((8,0,16,8),   (40,0,48,8)),
 'bottom': tex((16,0,24,8),  (48,0,56,8)),
 'right':  tex((0,8,8,16),   (32,8,40,16)),
 'front':  tex((8,8,16,16),  (40,8,48,16)),
 'left':   tex((16,8,24,16), (48,8,56,16)),
 'back':   tex((24,8,32,16), (56,8,64,16)),
}
# hat-only layer (alpha where hat has pixels)
def hatonly(hatbox):
    a = np.array(skin.crop(hatbox))
    a[..., :3] = a[..., :3]
    return a
H = {
 'top':    hatonly((40,0,48,8)),
 'bottom': hatonly((48,0,56,8)),
 'right':  hatonly((32,8,40,16)),
 'front':  hatonly((40,8,48,16)),
 'left':   hatonly((48,8,56,16)),
 'back':   hatonly((56,8,64,16)),
}

# faces: TL, TR, BR, BL (3D, x right, y up, z to viewer), normal, shade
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

canvas_rgb = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
canvas_a   = np.zeros((SIZE, SIZE), dtype=np.float32)

SCALE = SIZE * 0.39   # cube side = 0.8 * 0.5*2 ... tune: side 1 -> SCALE px
CX = SIZE/2
CY = SIZE/2 - SIZE*0.04   # shift head up a little (shadow below)

def project(p):
    x, y, z = p
    return CX + x*SCALE, CY - y*SCALE

def draw_cube(texmap, only_hat=False, grow=1.0):
    for name, (verts, normal, shade) in FACES.items():
        n = R @ np.array(normal, dtype=float)
        if n[2] <= 0.02:   # back-facing
            continue
        pts3 = [R @ (np.array(v, dtype=float) * grow) for v in verts]
        p0, p1, p2, p3 = [project(p) for p in pts3]
        # affine: screen = p0 + u*(p1-p0) + v*(p3-p0)
        ax, ay = p1[0]-p0[0], p1[1]-p0[1]
        bx, by = p3[0]-p0[0], p3[1]-p0[1]
        det = ax*by - ay*bx
        if abs(det) < 1e-6: continue
        xs = [p0[0],p1[0],p2[0],p3[0]]; ys=[p0[1],p1[1],p2[1],p3[1]]
        x0, x1 = int(max(0, math.floor(min(xs)))), int(min(SIZE-1, math.ceil(max(xs))))
        y0, y1 = int(max(0, math.floor(min(ys)))), int(min(SIZE-1, math.ceil(max(ys))))
        if x1 < x0 or y1 < y0: continue
        yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
        dx = xx - p0[0]; dy = yy - p0[1]
        u = ( dx*by - dy*bx) / det
        v = (-dx*ay + dy*ax) / det
        m = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        if not m.any(): continue
        ti = np.clip((u*8).astype(int), 0, 7)
        tj = np.clip((v*8).astype(int), 0, 7)
        t = texmap[name]
        rgba = t[tj, ti].astype(np.float32)
        a = rgba[..., 3] / 255.0
        if only_hat:
            a = np.where(a > 0.01, 1.0, 0.0)
        a = np.where(m, a, 0.0)
        rgb = rgba[..., :3] * shade
        if only_hat:
            rgb = rgba[..., :3] * shade
        if grow != 1.0 and only_hat:
            # 帽层比头略大：保持同样采样
            pass
        # 合成 (source over)
        c = canvas_rgb[y0:y1+1, x0:x1+1]
        ca = canvas_a[y0:y1+1, x0:x1+1]
        out_a = a + ca*(1-a)
        out_rgb = np.where(out_a[..., None] > 1e-6,
                           (rgb*a[..., None] + c*ca[..., None]*(1-a[..., None])) / np.maximum(out_a[..., None], 1e-6),
                           c)
        canvas_rgb[y0:y1+1, x0:x1+1] = out_rgb
        canvas_a[y0:y1+1, x0:x1+1] = out_a

draw_cube(T, only_hat=False, grow=1.0)
draw_cube(H, only_hat=True, grow=1.06)   # 帽子层往外扩 4.5%

rgb = np.clip(canvas_rgb, 0, 255).astype(np.uint8)
alpha = np.clip(canvas_a*255, 0, 255).astype(np.uint8)
head = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')

# ── 阴影：下方偏移 + 高斯模糊 ──
a_img = Image.fromarray(alpha, 'L')
# 两层阴影：大而淡 + 小而深（贴纸浮起的感觉）
sh_wide = a_img.filter(ImageFilter.GaussianBlur(SIZE*0.038))
sh_tight = a_img.filter(ImageFilter.GaussianBlur(SIZE*0.014))
S1 = Image.new('L', (SIZE, SIZE), 0); S1.paste(sh_wide, (int(SIZE*0.020), int(SIZE*0.075)))
S2 = Image.new('L', (SIZE, SIZE), 0); S2.paste(sh_tight, (int(SIZE*0.010), int(SIZE*0.040)))
import numpy as _np
a1 = _np.asarray(S1).astype(float)/255.0*0.30
a2 = _np.asarray(S2).astype(float)/255.0*0.34
sh_a = 1 - (1-a1)*(1-a2)
sh = Image.fromarray((sh_a*255).astype('uint8'), 'L')
shadow_rgba = Image.new('RGBA', (SIZE, SIZE), (52, 38, 74, 0))
shadow_rgba.putalpha(sh)

out = Image.alpha_composite(shadow_rgba, head).convert('RGBA')
# 裁掉多余透明边，四周留 2%
bbox = out.getbbox()
pad = int(SIZE*0.02)
bbox = (max(0,bbox[0]-pad), max(0,bbox[1]-pad), min(SIZE,bbox[2]+pad), min(SIZE,bbox[3]+pad))
out = out.crop(bbox)
# 底为白纸：合成到白底另存一份预览
white = Image.new('RGBA', out.size, (255,255,255,255))
prev = Image.alpha_composite(white, out).convert('RGB')
out.save(OUT)
prev.save(OUT.replace('.png','_preview.png'))
print('saved', OUT, out.size)
