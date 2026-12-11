"""Export and inspect the actual result deck through installed PowerPoint."""
import json
from pathlib import Path
import win32com.client
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
BASE='SLM_M1_M2_Final_20261209'
qa=HERE/'qa'; qa.mkdir(exist_ok=True)
app=win32com.client.Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(HERE/(BASE+'.pptx')),ReadOnly=True,WithWindow=False)
issues=[]
try:
    deck.SaveAs(str(HERE/(BASE+'.pdf')),32)
    for i in range(1,deck.Slides.Count+1):
        slide=deck.Slides(i)
        slide.Export(str(qa/f'slide-{i:02}.png'),'PNG',1600,900)
        for shape in slide.Shapes:
            if shape.HasTextFrame and shape.TextFrame.HasText:
                if shape.TextFrame.TextRange.BoundHeight>shape.Height+3 or shape.TextFrame.TextRange.BoundWidth>shape.Width+3:
                    issues.append({'slide':i,'shape':shape.Name,'kind':'text_height_overflow'})
            if shape.Left< -1 or shape.Top< -1 or shape.Left+shape.Width>deck.PageSetup.SlideWidth+1 or shape.Top+shape.Height>deck.PageSetup.SlideHeight+1:
                issues.append({'slide':i,'shape':shape.Name,'kind':'off_canvas'})
finally: deck.Close()
paths=sorted(qa.glob('slide-*.png'))
montage=Image.new('RGB',(1500,300*((len(paths)+2)//3)),'#eeeeee')
for i,path in enumerate(paths):
    im=Image.open(path).convert('RGB'); im.thumbnail((480,270))
    tile=Image.new('RGB',(500,300),'#eeeeee'); tile.paste(im,(10,5))
    ImageDraw.Draw(tile).text((12,280),f'Slide {i+1}',fill='black')
    montage.paste(tile,((i%3)*500,(i//3)*300))
montage.save(qa/'montage.png')
(qa/'render_check.json').write_text(json.dumps({'renderer':'Microsoft PowerPoint 16','slides':len(paths),'issues':issues},indent=2)+'\n',encoding='utf-8')
print(json.dumps({'slides':len(paths),'issues':issues}))
