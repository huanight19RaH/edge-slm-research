// Run from repo root with the bundled artifact-tool dependency junction.
import fs from 'node:fs/promises';
import path from 'node:path';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';

const root=process.cwd();
const out=path.join(root,'outputs/01a256fe-7dca-7dd3-858d-519716ca5708');
const run=path.join(root,'results/m1_completion_20261209/cpu_8core_cap1200_v1');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path.join(root,'p1/results/p1_03_memory_budget.xlsx')));
await fs.mkdir(out,{recursive:true});
// The source generator stored leading '=' inside OOXML <f>, importing as '=='.
// Normalize all formulas in the three existing, affected sheets.
for(const sheet of wb.worksheets.items){
 const range=sheet.getUsedRange();
 const formulas=range.formulas;
 for(let r=0;r<formulas.length;r++)for(let c=0;c<formulas[r].length;c++)
  if(formulas[r][c])sheet.getCell(r,c).formulas=[[formulas[r][c].replace(/^=+/,'=')]];
}
const a=wb.worksheets.getItem('Assumptions');
const b=wb.worksheets.getItem('Memory Budget');
const log=wb.worksheets.getItem('Calibration Log');
const rows=[];
for(const quant of ['Q4_K_M','Q8_0']){
 const dir=path.join(run,quant);
 const config=JSON.parse(await fs.readFile(path.join(dir,'configuration.json'),'utf8'));
 const records=JSON.parse(await fs.readFile(path.join(dir,'results.json'),'utf8'));
 if(records.length!==6||records.some(r=>r.status!=='ok'||r.active_pinned_cores.join(',')!=='0,1,2,3,4,5,6,7'))throw Error('Incomplete eight-core evidence');
 const measured=records.filter(r=>!r.is_warmup);
 if(measured.length!==5)throw Error('Need five measured runs');
 rows.push([quant,512,config.model.bytes,config.preflight_memory.total_bytes,
  config.preflight_memory.system_used_bytes,Math.max(...measured.map(r=>r.peak_system_used_bytes)),
  Math.max(...measured.map(r=>r.peak_rss_bytes)),config.preflight_memory.swap_used_bytes,
  36864*512,Math.max(...measured.map(r=>r.peak_thermal_c)),
  `CPU8 cap1.2GHz/${quant}/configuration + results`,null,null,5]);
}
log.getRange('A1').values=[['P1-06: ĐỐI CHIẾU RAM TRÊN CPU 8 LÕI, 09/12/2026']];
log.getRange('A2').values=[['Hiệu chuẩn tại context512. Dư hệ thống không phải scratch cô lập. Context dài chỉ là ngoại suy, chưa kiểm nghiệm.']];
log.getRange('A4:J4').values=[['Quant','Context','Decode / Prefill','Dự toán system (GiB)','Trước nạp (GiB)','Peak system (GiB)','Peak RSS (GiB)','Swap trước nạp (GiB)','Thực − dự toán (GiB)','Điều kiện']];
log.getRange('A5:J8').clear({applyTo:'contents'});
for(let i=0;i<2;i++){
 const r=5+i,s=13+i,modelRow=i===0?5:11;
 log.getRange(`A${r}:C${r}`).values=[[rows[i][0],512,'8 / 8']];
 log.getRange(`D${r}:I${r}`).formulas=[[
  `='Memory Budget'!L${modelRow}`,`=E${s}/1024^3`,`=F${s}/1024^3`,
  `=G${s}/1024^3`,`=H${s}/1024^3`,`=F${r}-D${r}`]];
 log.getRange(`J${r}`).values=[['1.2GHz cap; 5 lượt, context512']];
}
log.getRange('A10').values=[['Dư hiệu chuẩn bao gồm ảnh hưởng runtime, page cache và ZRAM. Không cộng RSS vào Peak system.']];
log.getRange('A12:N12').values=[['Quant','Context','Tệp weights (bytes)','MemTotal (bytes)','Trước nạp (bytes)','Peak system (bytes)','Peak RSS (bytes)','Swap trước nạp (bytes)','KV payload (bytes)','Nhiệt đỉnh (°C)','Nguồn','Dư system (GiB)','Dư RSS (GiB)','Lượt đo']];
log.getRange('A12:N12').format.fill='#E8EEF5';
log.getRange('A12:N12').format.font.bold=true;
log.getRange('A13:N14').values=rows;
for(let r=13;r<=14;r++){
 log.getRange(`L${r}`).formulas=[[`=(F${r}-C${r}-I${r}-E${r})/1024^3`]];
 log.getRange(`M${r}`).formulas=[[`=(G${r}-C${r}-I${r})/1024^3`]];
}
log.getRange('A12:N12').copyFrom(log.getRange('A4:J4').resize(1,14),'all');
// Reapply source headers after copying only the existing visual grammar.
log.getRange('A12:N12').values=[['Quant','Context','Tệp weights (bytes)','MemTotal (bytes)','Trước nạp (bytes)','Peak system (bytes)','Peak RSS (bytes)','Swap trước nạp (bytes)','KV payload (bytes)','Nhiệt đỉnh (°C)','Nguồn','Dư system (GiB)','Dư RSS (GiB)','Lượt đo']];
log.getRange('A12:N12').format.fill='#E8EEF5';
log.getRange('A12:N12').format.font.bold=true;
log.getRange('A12:N14').format.font={name:'Calibri',size:11};
log.getRange('C13:I14').setNumberFormat('#,##0');
log.getRange('L13:M14').setNumberFormat('0.0000');
log.getRange('D5:I6').setNumberFormat('0.0000');
log.getRange('J13:J14').setNumberFormat('0.0');
log.getRange('J5:K14').format.wrapText=true;
log.getRange('A4:N4').format.rowHeight=48;
log.getRange('A12:N12').format.rowHeight=48;
log.getRange('A4:N4').format.wrapText=true;
log.getRange('A12:N12').format.wrapText=true;
log.getRange('A5:J6').format.rowHeight=42;
log.getRange('A13:N14').format.rowHeight=42;
for(const col of ['K','L','M','N'])log.getRange(`${col}1:${col}14`).format.columnWidth=22;
log.getRange('K1:K14').format.columnWidth=44;

a.getRange('A1').values=[['P1-03/P1-06: NGÂN SÁCH RAM HIỆU CHUẨN, 09/12/2026']];
a.getRange('A6').values=[['RAM Linux nhìn thấy, đo thực']];
a.getRange('B6').formulas=[[`=MAX('Calibration Log'!D13:D14)/1024^3`]];
a.getRange('D6').values=[['MemTotal trong preflight của hai cấu hình CPU8']];
a.getRange('B7').formulas=[['=6500000000/1024^3']];
a.getRange('A8').values=[['Ngưỡng cũ 6.5GiB, chỉ đối chiếu']];
a.getRange('D8').values=[['Không dùng làm trần nghiệm thu M1 hiện hành']];
a.getRange('D9').values=[['Tiêu chí tổng thể đề tài 6.8GB; M1 giữ trần6.5GB nghiêm ngặt hơn']];
a.getRange('A10').values=[['Hệ thống trước nạp, không phải headless']];
a.getRange('B10').formulas=[[`=MAX('Calibration Log'!E13:E14)/1024^3`]];
a.getRange('D10').values=[['Max hai preflight, desktop hiện hữu và ZRAM giữ nguyên']];
a.getRange('A11').values=[['Dư hệ thống hiệu chuẩn tại512']];
a.getRange('B11').formulas=[[`=MAX('Calibration Log'!L13:L14)`]];
a.getRange('D11').values=[['Residual fit từ Peak system; gồm cache/ZRAM, chưa cô lập runtime']];
a.getRange('B18').formulas=[['=2*B15*B16*B17*2']];
a.getRange('B19').formulas=[['=2*B15*B16*B17*34/32']];
a.getRange('D19').values=[['Q8_0 block32 +2bytes scale; lý thuyết, chưa chạy cacheQ8']];
a.getRange('B20').formulas=[[`='Calibration Log'!C13/1024^3`]];
a.getRange('B21').formulas=[[`='Calibration Log'!C14/1024^3`]];
a.getRange('D20').values=[['Artifact mới đã hash; byte count từ cấu hình CPU8']];
a.getRange('D21').values=[['Artifact mới đã hash; byte count từ cấu hình CPU8']];
const gguf=JSON.parse(await fs.readFile('results/board_baseline_20261209/gguf_rebuilt_manifest.json','utf8'));
if(gguf.artifacts.F16)a.getRange('B22').values=[[gguf.artifacts.F16.bytes/2**30]];
a.getRange('D22').values=[['F16 tham chiếu, chưa benchmark trên board']];
a.getRange('D5:D22').format.wrapText=true;
a.getRange('A5:D22').format.rowHeight=30;
a.getRange('B14').format.wrapText=true;
a.getRange('A14:D14').format.rowHeight=32;

b.getRange('A1').values=[['DỰ TOÁN RAM HIỆU CHUẨN TẠI CONTEXT512, CPU8 CÓ GIỚI HẠN XUNG']];
b.getRange('A2').values=[['Các context khác512 và cacheQ8 chỉ là ngoại suy. Dưới dự toán không bảo đảm tránh OOM hoặc thay thế phép đo M3.']];
b.getRange('K4').values=[['Dư system hiệu chuẩn (GiB)']];
b.getRange('J4').values=[['Hệ thống trước nạp (GiB)']];
b.getRange('N4').values=[['Headroom vs RAM Linux (GiB)']];
b.getRange('O4').values=[['Dự toán vs6.5GB SI']];
b.getRange('P4').values=[['Đối chiếu ngưỡng cũ6.5GiB']];
for(let r=5;r<=28;r++){
 const row=b.getRange(`A${r}:P${r}`).values[0];
 b.getRange(`D${r}`).formulas=[[`=Assumptions!B${row[1]==='Q4_K_M'?20:21}`]];
 b.getRange(`E${r}:G${r}`).formulas=[['=Assumptions!B15','=Assumptions!B16','=Assumptions!B17']];
 b.getRange(`I${r}`).formulas=[[`=IF(C${r}="FP16",Assumptions!$B$18,Assumptions!$B$19)*H${r}/1024^3`]];
 b.getRange(`L${r}`).formulas=[[`=SUM(D${r},I${r}:K${r})`]];
 b.getRange(`O${r}`).formulas=[[`=IF(H${r}>0,IF(L${r}<=Assumptions!$B$7,"DƯỚI DỰ TOÁN","VƯỢT DỰ TOÁN"),"THIẾU CONTEXT")`]];
 b.getRange(`P${r}`).formulas=[[`=IF(H${r}>0,IF(L${r}<=Assumptions!$B$8,"CŨ: DƯỚI","CŨ: VƯỢT"),"THIẾU CONTEXT")`]];
}
b.getRange('A4:P4').format.wrapText=true;
b.getRange('A4:P4').format.rowHeight=48;
b.getRange('O5:P28').format.wrapText=true;
b.getRange('O5:P28').format.rowHeight=30;
wb.recalculate();
const baseline=b.getRange('L5').values[0][0];
const kv512=b.getRange('I5').values[0][0];
b.getRange('H5').values=[[1024]];wb.recalculate();
if(Math.abs(b.getRange('L5').values[0][0]-baseline-kv512)>1e-8)throw Error('Context sensitivity failed');
b.getRange('H5').values=[[null]];wb.recalculate();
if(b.getRange('O5').values[0][0]!=='THIẾU CONTEXT')throw Error('Missing context not flagged');
b.getRange('H5').values=[[0]];wb.recalculate();
if(b.getRange('O5').values[0][0]!=='THIẾU CONTEXT')throw Error('Invalid zero context not flagged');
b.getRange('H5').values=[[512]];wb.recalculate();
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!',options:{useRegex:true,maxResults:20},summary:'Final error scan'})).ndjson);
console.log((await wb.inspect({kind:'table',range:"'Calibration Log'!A4:J6",include:'values,formulas',tableMaxRows:3,tableMaxCols:10,maxChars:2400})).ndjson);
for(const sheet of wb.worksheets.items){
 const range=sheet.name==='Calibration Log'?'A1:J8':sheet.name==='Memory Budget'?'A1:P16':'A1:D22';
 const preview=await wb.render({sheetName:sheet.name,range,scale:1,format:'png'});
 await fs.writeFile(path.join(out,'after-'+sheet.name.replaceAll(' ','-')+'.png'),new Uint8Array(await preview.arrayBuffer()));
}
const rawPreview=await wb.render({sheetName:'Calibration Log',range:'A10:N14',scale:1,format:'png'});
await fs.writeFile(path.join(out,'after-Calibration-Raw.png'),new Uint8Array(await rawPreview.arrayBuffer()));
await (await SpreadsheetFile.exportXlsx(wb)).save(path.join(out,'empirical_memory_budget.xlsx'));
console.log('Saved calibrated workbook; source template preserved.');
