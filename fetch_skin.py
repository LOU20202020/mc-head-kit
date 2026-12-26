# -*- coding: utf-8 -*-
"""按 MC 用户名从 Mojang 官方接口取皮肤（64×64 RGBA PNG）。
用法: python fetch_skin.py <Name> [outdir]
输出: <outdir>/<官方名>_skin.png ，并 stdout 打印 NAME_STR=... / SKIN_PATH=...
不要用 crafatar / mc-heads（有旧缓存，会拿到别人/旧版皮肤）。
"""
import sys, os, json, base64, urllib.request

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'bookpress-skin-fetch/1.0'})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()

def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'LOU0122'
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))

    j = json.loads(get('https://api.mojang.com/users/profiles/minecraft/' + name).decode('utf-8'))
    uuid, official = j['id'], j['name']
    # 官方名的大小写可能与输入不同 —— 名字牌用 official

    p = json.loads(get('https://sessionserver.mojang.com/session/minecraft/profile/' + uuid).decode('utf-8'))
    tex = None
    for prop in p.get('properties', []):
        if prop['name'] == 'textures':
            tex = json.loads(base64.b64decode(prop['value']).decode('utf-8'))
    skin_url = tex['textures']['SKIN']['url']
    data = get(skin_url)
    out = os.path.join(outdir, official + '_skin.png')
    open(out, 'wb').write(data)
    try:
        from PIL import Image
        im = Image.open(out)
        print('size', im.size, im.mode)
        assert im.size == (64, 64), '不是标准 64x64 皮肤'
    except Exception as e:
        print('warn:', e)
    print('NAME_STR=' + official)
    print('SKIN_PATH=' + out)

if __name__ == '__main__':
    main()
