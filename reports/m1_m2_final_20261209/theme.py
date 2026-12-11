from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.chart.data import CategoryChartData

INK='131516'; TEAL='107895'; RED='9A2515'; GRAY='666666'; RULE='D3D3D3'
PALETTE=[TEAL,RED,'78969F']


class Deck:
    def __init__(self):
        self.prs=Presentation()
        self.prs.slide_width=Inches(13.333); self.prs.slide_height=Inches(7.5)
        self.story=[]

    def text(self,s,x,y,w,h,value,size=22,color=INK,bold=False):
        shape=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
        tf=shape.text_frame; tf.word_wrap=True
        tf.margin_left=tf.margin_right=Inches(.02)
        tf.margin_top=tf.margin_bottom=Inches(.02)
        for i,line in enumerate(str(value).split('\n')):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
            p.text=line; p.font.name='Segoe UI'; p.font.size=Pt(size)
            p.font.color.rgb=RGBColor.from_string(color); p.font.bold=bold
            p.space_after=Pt(8)
        return shape

    def box(self,s,x,y,w,h,color='F2F8FA'):
        shape=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
        shape.shadow.inherit=False
        shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor.from_string(color)
        shape.line.fill.background()

    def slide(self,title,subtitle,source,cue,artifact,seconds=50):
        s=self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.text(s,.55,.35,12.2,.65,title,30).name='Title'
        self.text(s,.55,1.1,12.2,.6,subtitle,18,TEAL).name='Subtitle'
        self.box(s,.55,6.93,12.2,.012,RULE)
        self.text(s,.55,7.02,11.65,.28,source,10,GRAY)
        self.text(s,12.1,7.02,.6,.28,f'{len(self.prs.slides):02}',10,GRAY)
        s.notes_slide.notes_text_frame.text=f'{cue}\nNguồn: {source}\nThời lượng: {seconds} giây. Xem claim_ledger.json và báo cáo cùng thư mục để truy vết.'
        self.story.append({'slide':len(self.prs.slides),'takeaway':title,'headline':title,
                           'visual_artifact':artifact,'annotations':subtitle,'speaker_notes':cue,
                           'source':source,'timing_seconds':seconds})
        return s

    def table(self,s,headers,rows,widths,y=2,row_h=.85,size=19):
        x=.7
        for v,w in zip(headers,widths):
            self.text(s,x,y,w,.5,v,size,TEAL,True); x+=w
        self.box(s,.7,y+.55,sum(widths),.012,RULE)
        for i,row in enumerate(rows):
            x=.7
            for v,w in zip(row,widths):
                self.text(s,x,y+.73+i*row_h,w,row_h-.06,v,size); x+=w
        self.box(s,.7,y+.73+len(rows)*row_h,sum(widths),.012,RULE)

    def chart(self,s,categories,series,x=.7,y=2.1,w=8.0,h=4.4,maximum=None,kind=XL_CHART_TYPE.COLUMN_CLUSTERED):
        data=CategoryChartData(); data.categories=categories
        for name,values in series: data.add_series(name,values)
        chart=s.shapes.add_chart(kind,Inches(x),Inches(y),Inches(w),Inches(h),data).chart
        chart.chart_style=2; chart.has_legend=len(series)>1
        if chart.has_legend:
            chart.legend.position=XL_LEGEND_POSITION.BOTTOM
            chart.legend.include_in_layout=False; chart.legend.font.size=Pt(13)
            chart.legend.font.name='Segoe UI'
        for i,series in enumerate(chart.series):
            series.format.fill.solid(); series.format.fill.fore_color.rgb=RGBColor.from_string(PALETTE[i%3])
            series.format.line.color.rgb=RGBColor.from_string(PALETTE[i%3])
        chart.category_axis.tick_labels.font.size=Pt(15)
        chart.category_axis.tick_labels.font.name='Segoe UI'
        chart.value_axis.tick_labels.font.size=Pt(13)
        chart.value_axis.tick_labels.font.name='Segoe UI'
        chart.value_axis.major_gridlines.format.line.color.rgb=RGBColor.from_string(RULE)
        chart.value_axis.major_gridlines.format.line.width=Pt(.75)
        chart.value_axis.minimum_scale=0
        if maximum is not None: chart.value_axis.maximum_scale=maximum
        return chart
