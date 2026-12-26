import math, sys, os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

SKIN = os.environ.get('SKIN_PATH', 'C:/Users/82954/AppData/Local/Temp/skin_LOU0122.png')
OUT  = sys.argv[1] if len(sys.argv) > 1 else 'C:/Users/82954/AppData/Local/Temp/mc_head_tag.png'
YAW  = float(sys.argv[2]) if len(sys.argv) > 2 else -26.0
PITCH= float(sys.argv[3]) if len(sys.argv) > 3 else 16.0
SIZE = 1200
NAME = os.environ.get('NAME_STR', 'LOU0122')
HERE = os.path.dirname(os.path.abspath(__file__))
TAGFONT = os.path.join(HERE, 'font', 'minecraft_font.ttf')
if not os.path.exists(TAGFONT):
    TAGFONT = 'C:/Users/82954/projects/endpaper/apps/app-frontend/src/assets/font/minecraft_font.ttf'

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
CY = SIZE/2 - SIZE*0.02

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

def draw_quad(p0, p1, p3, shade, texmap=None, name=None):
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
    t = texmap[name]
    ti = np.clip((u*8).astype(int), 0, 7); tj = np.clip((v*8).astype(int), 0, 7)
    rgba = t[tj, ti].astype(np.float32)
    a = np.where(m, rgba[..., 3]/255.0, 0.0)
    rgb = rgba[..., :3]*shade
    composite(x0, x1, y0, y1, rgb, a)

def draw_cube(texmap, grow=1.0):
    for name, (verts, normal, shade) in FACES.items():
        n = R @ np.array(normal, dtype=float)
        if n[2] <= 0.02: continue
        pts = [project(R @ (np.array(v, dtype=float)*grow)) for v in verts]
        draw_quad(pts[0], pts[1], pts[3], shade, texmap=texmap, name=name)

draw_cube(T)
draw_cube(H, grow=1.06)

rgb = np.clip(canvas_rgb, 0, 255).astype(np.uint8)
alpha = np.clip(canvas_a*255, 0, 255).astype(np.uint8)
head = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')

# ── 阴影 ──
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
out = Image.alpha_composite(shadow_rgba, head).convert('RGBA')  # 1200x1200

# ── 3D 名字牌：与头同一等轴透视 (yaw/pitch)，浮在头顶上方 ──
tag_tex_w, tag_tex_h = 760, 200
tag = Image.new('RGBA', (tag_tex_w, tag_tex_h), (0,0,0,0))
d2 = ImageDraw.Draw(tag)
d2.rectangle([0,0,tag_tex_w-1,tag_tex_h-1], fill=(0,0,0,120))
# MC 像素字
Fsz = 10
while True:
    ff = ImageFont.truetype(TAGFONT, Fsz)
    bb = ff.getbbox(NAME)
    if (bb[3]-bb[1]) >= tag_tex_h*0.52: break
    Fsz += 1
tw_, th_ = bb[2]-bb[0], bb[3]-bb[1]
tx0 = (tag_tex_w - tw_)//2 - bb[0]; ty0 = (tag_tex_h - th_)//2 - bb[1]
sh_ = max(2, th_//10)
d2.text((tx0+sh_, ty0+sh_), NAME, font=ff, fill=(63,63,63,255))
d2.text((tx0, ty0), NAME, font=ff, fill=(255,255,255,255))
tag_np = np.array(tag).astype(np.float32)
TH_, TW_ = tag_np.shape[:2]

# 牌面几何（立方体单位）：宽 W0、高 H0、在 z=0 平面竖立，浮在头顶上方 gap
W0 = 1.573; H0 = 1.573 * tag_tex_h/tag_tex_w   # 保持纹理比例
GAP = 0.22; Y1 = 0.5 + GAP + H0; Y0 = 0.5 + GAP; ZP = 0.0; D0 = 0.035
plate_corners = [(-W0/2, Y1, ZP), (W0/2, Y1, ZP), (W0/2, Y0, ZP), (-W0/2, Y0, ZP)]  # TL TR BR BL

p_rgb = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
p_a   = np.zeros((SIZE, SIZE), dtype=np.float32)
pts = [project(R @ np.array(c, dtype=float)) for c in plate_corners]
p0, p1, p2, p3 = pts
ax, ay = p1[0]-p0[0], p1[1]-p0[1]
bx, by = p3[0]-p0[0], p3[1]-p0[1]
det = ax*by - ay*bx
xs = [p[0] for p in pts]; ys=[p[1] for p in pts]
x0 = int(max(0, math.floor(min(xs)))); x1 = int(min(SIZE-1, math.ceil(max(xs))))
y0 = int(max(0, math.floor(min(ys)))); y1 = int(min(SIZE-1, math.ceil(max(ys))))
yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
dx = xx - p0[0]; dy = yy - p0[1]
u = ( dx*by - dy*bx) / det
v = (-dx*ay + dy*ax) / det
m = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
ti = np.clip((u*TW_).astype(int), 0, TW_-1); tj = np.clip((v*TH_).astype(int), 0, TH_-1)
rgba = tag_np[tj, ti]
pa = np.where(m, rgba[...,3]/255.0, 0.0)
p_rgb[y0:y1+1, x0:x1+1] = rgba[..., :3]
p_a[y0:y1+1, x0:x1+1] = pa
# 板的厚度：右侧面 & 顶面（浅灰，带 alpha）
def solid_quad(corners, rgba):
    pts_ = [project(R @ np.array(c, dtype=float)) for c in corners]
    q0,q1,q3 = pts_[0], pts_[1], pts_[3]
    aX, aY = q1[0]-q0[0], q1[1]-q0[1]
    bX, bY = q3[0]-q0[0], q3[1]-q0[1]
    dt = aX*bY - aY*bX
    if abs(dt) < 1e-6: return
    xs_=[p[0] for p in pts_]; ys_=[p[1] for p in pts_]
    X0=int(max(0,math.floor(min(xs_)))); X1=int(min(SIZE-1,math.ceil(max(xs_))))
    Y0i=int(max(0,math.floor(min(ys_)))); Y1i=int(min(SIZE-1,math.ceil(max(ys_))))
    if X1<X0 or Y1i<Y0i: return
    YY, XX = np.mgrid[Y0i:Y1i+1, X0:X1+1]
    dx_ = XX - q0[0]; dy_ = YY - q0[1]
    u_ = ( dx_*bY - dy_*bX)/dt
    v_ = (-dx_*aY + dy_*aX)/dt
    mm = (u_>=0)&(u_<1)&(v_>=0)&(v_<1)
    aa = np.where(mm, rgba[3]/255.0, 0.0)
    for c in range(3): p_rgb[Y0i:Y1i+1, X0:X1+1, c] = np.where(mm, rgba[c], p_rgb[Y0i:Y1i+1, X0:X1+1, c])
    p_a[Y0i:Y1i+1, X0:X1+1] = np.maximum(p_a[Y0i:Y1i+1, X0:X1+1], aa)
solid_quad([(W0/2,Y1,ZP),(W0/2,Y1,ZP+D0),(W0/2,Y0,ZP+D0),(W0/2,Y0,ZP)], (95,95,105,190))   # 右侧
solid_quad([(-W0/2,Y1,ZP),(W0/2,Y1,ZP),(W0/2,Y1,ZP+D0),(-W0/2,Y1,ZP+D0)], (150,150,160,190))  # 顶面
# 再做一次正面（覆盖在侧面交界上）
p_a_front = p_a.copy()
plate_img = Image.fromarray(np.dstack([np.clip(p_rgb,0,255).astype(np.uint8), np.clip(p_a*255,0,255).astype(np.uint8)]), 'RGBA')
out = Image.alpha_composite(out, plate_img).convert('RGBA')
canvas2 = out
newH = SIZE

bbox = canvas2.getbbox(); pad = int(SIZE*0.02)
bbox = (max(0,bbox[0]-pad), max(0,bbox[1]-pad), min(SIZE,bbox[2]+pad), min(newH,bbox[3]+pad))
final = canvas2.crop(bbox)
Image.alpha_composite(Image.new('RGBA', final.size, (255,255,255,255)), final).convert('RGB').save(OUT.replace('.png','_preview.png'))
final.save(OUT)
print('saved', OUT, final.size)
