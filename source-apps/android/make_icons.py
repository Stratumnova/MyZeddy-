"""Generate launch icons from this Android device's own color emoji font."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parent
FONT=Path('/proc/1/root/system/fonts/NotoColorEmojiLegacy.ttf')
font=ImageFont.truetype(str(FONT),109)
for app,emoji,bg in [('pet','🐣','#292033'),('school','📚','#222b3b')]:
    res=ROOT/app/'res'
    canvas=Image.new('RGBA',(256,256))
    ImageDraw.Draw(canvas).text((30,30),emoji,font=font,embedded_color=True)
    bbox=canvas.getbbox()
    if not bbox: raise RuntimeError(f'No emoji glyph for {app}')
    glyph=canvas.crop(bbox)
    for density,dp in [('mdpi',1),('hdpi',1.5),('xhdpi',2),('xxhdpi',3),('xxxhdpi',4)]:
        for adaptive in (False,True):
            size=int((108 if adaptive else 48)*dp)
            target=int((61 if adaptive else 35)*dp)
            icon=Image.new('RGBA',(size,size))
            if not adaptive:
                # Antialiased round-square legacy fallback.
                base=Image.new('RGBA',(size*4,size*4))
                ImageDraw.Draw(base).rounded_rectangle((0,0,size*4-1,size*4-1),radius=int(size*.22*4),fill=bg)
                icon=base.resize((size,size),Image.Resampling.LANCZOS)
            g=glyph.copy();g.thumbnail((target,target),Image.Resampling.LANCZOS)
            # For high-density targets the original glyph may need to be enlarged.
            ratio=target/max(glyph.size)
            g=glyph.resize(tuple(max(1,round(n*ratio)) for n in glyph.size),Image.Resampling.LANCZOS)
            icon.alpha_composite(g,((size-g.width)//2,(size-g.height)//2))
            dest=res/(('drawable-' if adaptive else 'mipmap-')+density)
            dest.mkdir(parents=True,exist_ok=True)
            icon.save(dest/('ic_foreground.png' if adaptive else 'ic_launcher.png'),optimize=True)
    p=res/'mipmap-anydpi-v26';p.mkdir(parents=True,exist_ok=True)
    (p/'ic_launcher.xml').write_text('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n  <background android:drawable="@color/icon_background"/>\n  <foreground android:drawable="@drawable/ic_foreground"/>\n</adaptive-icon>\n')
    p=res/'values';p.mkdir(parents=True,exist_ok=True)
    (p/'colors.xml').write_text(f'<resources><color name="icon_background">{bg}</color></resources>\n')
    print(app,emoji,'legacy + adaptive, 5 densities')
