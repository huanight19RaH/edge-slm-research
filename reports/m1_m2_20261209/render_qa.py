"""Render the actual PPTX through installed PowerPoint; inspect every slide."""
import json
from pathlib import Path
import win32com.client
from PIL import Image, ImageOps, ImageDraw

HERE=Path(__file__).resolve().parent
qa=HERE/'qa'
qa.mkdir(exist_ok=True)
app=win32com.client.Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(HERE/'SLM_M1_M2_Progress_20261209.pptx'),ReadOnly=True,WithWindow=False)
issues=[]
try:
    deck.SaveAs(str(HERE/'SLM_M1_M2_Progress_20261209.pdf'),32)
    for i in range(1,deck.Slides.Count+1):
        slide=deck.Slides(i)
        slide.Export(str(qa/f'slide-{i:02}.png'),'PNG',1600,900)
        for sh in slide.Shapes:
            if sh.HasTextFrame and sh.TextFrame.HasText:
                tf=sh.TextFrame
                if tf.TextRange.BoundHeight > sh.Height+3:
                    issues.append({'slide':i,'shape':sh.Name,'kind':'possible_text_height_overflow',
                                   'height':sh.Height,'bound_height':tf.TextRange.BoundHeight})
            if sh.Left < -1 or sh.Top < -1 or sh.Left+sh.Width>deck.PageSetup.SlideWidth+1 or sh.Top+sh.Height>deck.PageSetup.SlideHeight+1:
                issues.append({'slide':i,'shape':sh.Name,'kind':'off_canvas'})
finally:
    deck.Close()
tiles=[]
for i,p in enumerate(sorted(qa.glob('slide-*.png')),1):
    im=Image.open(p).convert('RGB'); im.thumbnail((480,270))
    tile=Image.new('RGB',(500,300),'#e7e7e7'); tile.paste(im,(10,5))
    ImageDraw.Draw(tile).text((12,280),f'Slide {i}',fill='black'); tiles.append(tile)
montage=Image.new('RGB',(1500,300*((len(tiles)+2)//3)), '#e7e7e7')
for i,tile in enumerate(tiles): montage.paste(tile,((i%3)*500,(i//3)*300))
montage.save(qa/'montage.png')
(qa/'render_check.json').write_text(json.dumps({'renderer':'Microsoft PowerPoint 16', 'slides':len(tiles),'issues':issues},indent=2)+'\n',encoding='utf-8')
print(json.dumps({'slides':len(tiles),'issues':issues}))
