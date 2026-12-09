"""Patch saved calculation metadata and verify a disposable copy in native Excel."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile
import xml.etree.ElementTree as ET


def patch_settings(book):
    with zipfile.ZipFile(book) as z: parts={n:z.read(n) for n in z.namelist()}
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    root=ET.fromstring(parts['xl/workbook.xml']); calc=root.find('{'+ns+'}calcPr')
    if calc is None: calc=ET.SubElement(root,'{'+ns+'}calcPr')
    calc.attrib.update(calcMode='autoNoTable',iterate='1',iterateCount='100',iterateDelta='0.001')
    parts['xl/workbook.xml']=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    if 'xl/theme/theme1.xml' in parts:
        theme=ET.fromstring(parts['xl/theme/theme1.xml']); a='{http://schemas.openxmlformats.org/drawingml/2006/main}'
        for name in ('majorFont','minorFont'):
            latin=theme.find('.//'+a+name+'/'+a+'latin')
            if latin is not None: latin.set('typeface','Calibri')
        parts['xl/theme/theme1.xml']=ET.tostring(theme,encoding='utf-8',xml_declaration=True)
    pending=book.with_suffix('.metadata.xlsx')
    with zipfile.ZipFile(pending,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in parts.items(): z.writestr(name,data)
    pending.replace(book)


def verify(book):
    import win32com.client
    report={'status':'FAILED','source_file_sha256':hashlib.sha256(book.read_bytes()).hexdigest()}
    with tempfile.TemporaryDirectory(prefix='slm_excel_verify_') as tmp:
        copy=Path(tmp)/'verification_copy.xlsx'; shutil.copyfile(book,copy)
        app=win32com.client.DispatchEx('Excel.Application'); app.Visible=False; app.DisplayAlerts=False
        opened=None
        try:
            opened=app.Workbooks.Open(str(copy),UpdateLinks=0,ReadOnly=False,CorruptLoad=0)
            app.CalculateFullRebuild()
            assert opened.Sheets.Count==3
            build=opened.Worksheets('Memory Budget'); raw=opened.Worksheets('Calibration Log'); assumptions=opened.Worksheets('Assumptions')
            original=build.Range('L5').Value2; kv=build.Range('I5').Value2
            independent=raw.Range('F14').Value2
            total=raw.Range('C13').Value2/2**30+raw.Range('I13').Value2/2**30
            total+=max(raw.Range('E13').Value2,raw.Range('E14').Value2)/2**30
            total+=max(raw.Range('L13').Value2,raw.Range('L14').Value2)
            assert abs(original-total)<1e-9
            build.Range('H5').Value2=1024; app.CalculateFullRebuild()
            assert abs(build.Range('L5').Value2-original-kv)<1e-9
            build.Range('H5').ClearContents(); app.CalculateFullRebuild()
            assert build.Range('O5').Value2=='THIẾU CONTEXT'
            build.Range('H5').Value2=0; app.CalculateFullRebuild()
            assert build.Range('O5').Value2=='THIẾU CONTEXT'
            build.Range('H5').Value2=512
            old_threshold=assumptions.Range('B7').Formula
            assumptions.Range('B7').Value2=original; app.CalculateFullRebuild()
            assert build.Range('O5').Value2=='DƯỚI DỰ TOÁN'
            assumptions.Range('B7').Value2=original-0.000001; app.CalculateFullRebuild()
            assert build.Range('O5').Value2=='VƯỢT DỰ TOÁN'
            assumptions.Range('B7').Formula=old_threshold; app.CalculateFullRebuild()
            assert abs(build.Range('L5').Value2-original)<1e-9
            assert raw.Range('F14').Value2==independent
            errors=[]
            for sheet in opened.Worksheets:
                try: formulas=sheet.UsedRange.SpecialCells(-4123)
                except Exception: continue
                for cell in formulas:
                    text=str(cell.Text)
                    if text.startswith(('#REF!','#DIV/0!','#VALUE!','#NAME?','#N/A','#NUM!','#NULL!')):
                        errors.append(sheet.Name+'!'+cell.Address)
            assert not errors,errors
            report.update(status='PASSED',native_engine='Microsoft Excel '+str(app.Version),
                          workbook_sheets=3,formula_errors=errors,
                          q4_projected_system_gib=original,q8_projected_system_gib=build.Range('L11').Value2,
                          tests=['Independent arithmetic','Context512 to1024 sensitivity','Missing context',
                                 'Zero context','Inclusive threshold boundary','Over-budget boundary',
                                 'Unchanged independent actual','Restored starting inputs','All formula cells checked'])
        finally:
            if opened is not None: opened.Close(SaveChanges=False)
            app.Quit()
    assert hashlib.sha256(book.read_bytes()).hexdigest()==report['source_file_sha256']
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('book'); parser.add_argument('--report',required=True)
    args=parser.parse_args(); book=Path(args.book).resolve(); patch_settings(book)
    result=verify(book); Path(args.report).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
