# M3 execution checkpoint — 09/12/2026

## Trạng thái đã kiểm tra14/12/2026 — toàn bộ thu dữ liệu đã xong

G256NPUfull60 đã COMPLETED,61native gồmwarmup,raw replayauditđạt. ArchiveSHA
`727307b12caa9a2605abe5a82040a5e02137f8af9a85286095c958166385dbc3`;
48observedEOS/12ambiguousboundary,WAITING0,peak5037162496bytes/66.538C.
Storedpolicy+live sysfs khớp,no native/collector process. Không rerun thínghiệm.

Đã export/audit và push QUALITYbranch commit `769ad02`: đủ4formats×60=240rawanswers,
source_manifest_v3/fresh run_v3, automaticmetrics55/60 mỗiformat=220items.
Ba modelcũ cósummarykhớp run_v2exact;IFEvaldenominators15prompts/20constraints
mỗiformatđãkiểm. Cùngfrozencode/officialrefs,khôngtuneparser saukhithấykếtquả.
Xem `results/m3_quality_metrics_20261214/run_v3/README.md` trênQUALITYbranch.

M1/M2technicalđãxongscopeđăngký. M3contextCPU/NPUvàrawquality/automaticmetrics
đãxong;M3chưađóng vìTruthfulQA/content-faithfulness/localrubricreviewvà
independent-review/integration gatescònmở. Khôngoverallqualitypercentage/M3PASS.
Cácjobcủađợtnàyđãkếtthúc,lịchtựtiếptục đãbịxóatheoyêucầungườidùng;
khôngtạolạilịch. M3changesởnhánhriêng,chưamergevàomain. M4chưachạy.

## Cập nhật14/12/2026 03:35UTC / 10:35 Việt Nam

W8NPUfull60 đãCOMPLETED/rawreplayauditđạt,51observedEOS/9ambiguousboundary,WAITING0,peak4750573568bytes/66.538C. Policybefore/after+actualsysfsunchanged/nativeprocesshết. ArchiveSHA `b61604830569b965e8d0985c93ca5ce2d5e7e7450a1070e1e070058643cef542`,QUALITYbranch `results/m3_quality_npu_w8_20261214/`,đãpush0dda356. KhôngrerunCPUQ4/Q8/W8fullhoặcCPU/NPUcontext.

G256pilot4IDs đãPILOT_COMPLETED_RAW_PENDING_REVIEW/rawaudit+manualcollectionreviewđạt:4observedEOS151645,WAITING0,validUTF8VI/exactcounts/settings/RKNPU,peak5046796288bytes/62.846C. Actualsysfs/profileunchanged/processhết. ArchiveSHA `2412c8fc99bee0f885d8c2c37391cac2d6e094877d9f34eb3001f20755b7a891`,QUALITYbranch `results/m3_quality_npu_g256_pilot_20261214/`. Collectionmechanicsacceptedkhôngphảicorrectness.

Đãlaunch G256NPUFULL60,parent2731894, output `/home/orangepi/slm_codex_runs/20261209/m3_quality_npu_g256_full_v1`,launcherfilecùngtên.launcher.txt, code/binary/runtimekhôngđổi,cùngdataset/caps/naturalEOS/guard. Launchreceipt QUALITYbranch `results/m3_quality_preparation_20261209/npu_g256_full_launch.json`. Latest03:35UTC RUNNING/noerror/native_items6(warmup+5answers). Khônglaunchtrùng/compile/transferjobboardkhác. Khi fullxong61native/60answers/processhết,thuarchive/hash/audit_npu_quality.py vàpolicyactualsysfs. Nếuexportdecoderfailnhưngnative61đủ,giữraw/điềutra/replaytrướckhireruninference.

Hostautomaticmetrics đãIMPLEMENT cho55/60items/mỗiCPUQ4/Q8/NPUW8,QUALITYbranch `results/m3_quality_metrics_20261214/run_v2/`,README/methods/diagnostics/pins. Scorercode7342cd8frozenbeforerun_v1,officialIFEvaladapter5f9829afrozenbeforerun_v2;latestqualitycommit5ecbec0đãpush. OfficialSQuADparity104casesđạt,ROUGE-L0.1.2stemmerTrue,officialIFEvalstrictsourcee6890f85757dd84e27ca6df2dd30651dafad28e0/hashrefs/NLTKhash,dropNoneunionkwargsONLY,15prompts/20constraints. Selected52testsđạt. Helperprepare_quality_scoring_refs+requirements-m3-scoring.txt/isolatedoutputsenv đểreproduce,khôngđổi globalenvironment. Fullcleandepinstallchưaindependentreview.

QUANTRỌNG: lowstrictnumeric1/10(Q8),3/10(Q4),2/10(W8) chủyếumissing####/literal<final_number>vàcaps;all1/3/2extractednumbersđúng. Q8eval001tính18nhưngprintplaceholder cuối. KhôngsuyraQ8khônggiảiđược9bài;khôngtuneparser/prompt/budget/rerunđểlàmđẹpđiểm. XQuADEM0penalizessentence/paraphrase,ROUGEnotfaithfulness,IFEvalonlyregisteredconstraintsnotallsemantics. Khôngoverallpercentage/officialMTBench/hallucination/faithfulnessinvented. TruthfulQA5+contentreview/independentreviewgatecònthiếu.

Bướctới: đợiG256full,appendarchive/hashvàosourcesMANIFESTMỚI,runsamescorer+officialrefsfresh `run_v3` đểđủ4formats,giữv1/v2. Tiếpbảnreviewnộidung/limitscómethodrationale+provisionalnếuchưareviewđộclập,bàngiaoM3evidencevàcácgatecònmở. Fetch/review/testtrướctíchhợpM3branches/main,bảotoànuserchanges. KhôngM3PASSchỉvìpartialmetric/raw;khôngslidestrunggian/khôngM4.

## Cập nhật13/12/2026 14:51UTC / 21:51 Việt Nam

Q4FULL60 đã RAW_COLLECTION_COMPLETED_UNSCORED/60IDs/rawreplayauditđạt,50EOS/10limit,countsdelta0all60/cache0/no truncation/settingsđúng. Actualsysfs/profile restore original/processhết. ArchiveSHA `b1e7d9a1d617908c38099c0f871eb26e17646a97c49624d11129e8586b1f8f5e`,audit/README trênQUALITYbranch `results/m3_quality_q4_cpu_20261213/`, đãpush903ab04. Peakwholelife3907403776bytes/58.23C. KhôngrerunCPUQ4/Q8 hoặccontextCPU/NPU;chưacóqualityscores.

NPUresidentquality đãIMPLEMENT/ARMcompile/link/host44tests/syntaxcheckđạt,qualitysourcecommit6d3979b, files `runtime/rkllm/src/quality_resident.cpp`, `benchmarks/collect_npu_quality.py`, `benchmarks/audit_npu_quality.py` (903ab04). Boardcodedir `/home/orangepi/slm_codex_runs/20261209/m3_npu_quality_code`,nativebinary`quality_resident`SHA `dcf326033c9748fdd42ee6c0de0e216fac58393a53abd89a5d5503a467998410`,runtimehashf25e…khớp. GiữM1/performancebinaries/codegiữnguyên. NaturalEOS/topk1/temp0/repeat1.1/runtime512/peritemlimits,clearKV/initresident,rawhex/IDs/allstates,counters/stopobservabilitypreserved,seedunavailableSDK.

W8pilot4IDs đã PILOT_COMPLETED_RAW_PENDING_REVIEW, rawreplayauditvàmanualprotocolreviewđạt:3observedEOS151645,1boundaryambiguousat128,WAITING0,UTF8VIhợp lệ,exactprefillcounts,driverRKNPUcard1. Peak4766781440bytes/63.769C,policybefore/after+actualsysfskhớp/nativeprocesshếttrướcfull. ArchiveSHA `b3846c6e83c023e2a137c697563d8c6129c1bfbf2c408424f82a6d3e607a77d7`,audit+acceptanceREADME trênQUALITYbranch `results/m3_quality_npu_w8_pilot_20261213/`,commit4902750đãpush. Collectionmechanicsaccepted,khôngphảianswercorrectness/qualityscore. RawEOSmarkersgiữ,laternormalizationphảikhairõ.

Đã launch W8 NPUFULL60parent2504263, output `/home/orangepi/slm_codex_runs/20261209/m3_quality_npu_w8_full_v1`,launcherfilecùngtên.launcher.txt. Latest14:51RUNNING/noerror/native_items0(hash/load). Đọcactualreceipt/process; native_results.jsonl đếmitems(include warmup),completed_ids chỉpopulatesaunativeexit. Khônglaunchtrùng/compile/transfer/boardjobkháckhifullactive. JoboriginalW8model`models/pinned-w8a8-3b.rkllm`SHA38fda31f…max2048, khôngdùnggraph4608choquality. Khi fullxongthuarchive/audit60,kiểmpolicy/sysfs/process/rkNPU. Nếunative61rowsđủmàdecode/exportfail,giữraw/điềutra/replaytrước,khoanreruninference.

Bướctới: G256qualitypilot4IDs rồifreshfull60cùngnative/runtime,originalmodel`models/pinned-w8a8-g256-3b.rkllm`SHAa50ef33529e21aa96a2ab1d0d575d4fe70a1753467024170c19a5e00074caf7e. Hostverifiedscoringcóthểlàmtronglúcboardrun;đọclatestplanQUALITYbranch,chưaimplementmetrics/khônginventscore. ChưagọiM3PASS/khônglàmslidestrunggian.

## Cập nhật 17:26 UTC09/12 / 00:26 ngày10/12 Việt Nam

Q4pilot đãPILOT_COMPLETED/4IDs,rawreplayauditđạt,3EOS/1lengthlimit(nativecountsdelta0), exactinput/sampling/cache0/no truncation. Wholelifepeak system3325640704bytes/temp57.307C. Storedprofile+independentactualsysfsrestoređạt/processhết trướcfulljob. ArchiveSHA `28c87d3806c4800146496b45e592d4850263cb07f5de77c4e7156f148c624da9`/audit ở qualitybranch `results/m3_quality_q4_pilot_20261209/`,commit `42f4d20` đãpush. Khôngrerunpilot/không dùngpilotanswerthayfull.

Đã launch Q4FULL60 mới,parent1127749,output `/home/orangepi/slm_codex_runs/20261209/m3_quality_q4_full_v1`,launcherfilecùngtên.launcher.txt,codeec41f91/collectorSHA820d92…khôngđổi trong `.../m3_quality_q4_code`. CanonicalreceiptRUNNING/0ID/noerror tại latestcheck. Chờactualcompletion/cleanup+actualfrequencyrestore,thuarchive/hash/auditall60rồimớichấm. KhôngNPU/compile/transferjobtrênboardkhiQ4active. Q8FULL60vàtoànbộCPU/NPUcontexts đãxong,khôngrerun.

Qualitybranch42f4d20 thêm `benchmarks/npu_quality_contract.py` +8tests,selected42testsđạt. CHỈprovisionalpurecontract,CHƯAnativeC++runner/collector/realpilot. HeadercóWAITING1 (trướcđómôtảthiếustatenày);repositoryllm_demo chỉprintNORMALtext. ContractgiữWAITINGbytes/IDsriêng,ghépNORMALbytestrướcUTF8decode,khôngdoubleappendWAITING. EOS151645/151643đãcheckpinnedgeneration_config;RKLLMParamkhôngseedfield. PhảighiobservedEOS/inferredbelowcap/ambiguousatcapvàSDKreasonunavailable,khôngpretendSDKreportedreason/seed42. TiếptụcimplementNPUresidentqualityrunner+guard/rawmetadata/losslesscallback vàactualpilot khi boardrảnh;verifiedscoringvẫnthiếu,khônggọiM3PASS.

## Cập nhật 16:25 UTC / 23:25 giờ Việt Nam

NPUcontextremaining7 đãCOMPLETED đủ7cases; parent1089381/children đãhết/boardrảnh trướcQ4pilot. ArchiveSHA `d2c9b67f7ab612de6c76757847f5857d45802e6047a9e370e1fe275c12faf8d5`,raw+remaining7audit/combinedsummary ở `results/m3_npu_context_20261209/`,commit `719337f` đãpush. Cộngfirstpilotthành8cases/48runs/40measured, counts/hash/events/RKNPU/guardđạt. W8TTFT512/1024/2048/4096=3.614/7.976/18.245/53.932s;G256=6.708/14.471/32.048/80.141s. TPStại4096=5.009/3.533. Maxsystemwholeprocess4.630GiB/temp70.23C. KhôngchạylạiCPU/NPUcontext. Chưa suy chấtlượngtừspeed,khônggọiKVcôlập.

Đãlaunch Q4qualitypilot4IDs lúc16:21UTC,parent1105487, boardcode `.../m3_quality_q4_code/benchmarks` riêng,sourceec41f91, out `/home/orangepi/slm_codex_runs/20261209/m3_quality_q4_pilot_v1`, launcherfilecùngtên.launcher.txt. Qualitybranchcommit `6cde785` đãpushlaunch/sourcehashreceiptvàplan. CollectorSHA820d92cb7ea1109c9aeea3928b15ebd3128bc973d9f951c57460b3dc2238e7da đãđốichiếuboard. Lúc16:24:37receiptRUNNING/0ID,warmupđãxong,eval001đangsinh~185tokens,temp54.538C,khôngerror. Chưa nhậnpilotcompleted. KHÔNGlaunchtrùng/chạyNPU/compiletransfertrênboardkhiQ4active. Khi4IDđủ/pilotCOMPLETED/cleanuprestored, thuarchive/hash/replay `benchmarks/audit_cpu_quality.py` trênQUALITYbranch (supportsQ4),rồifreshfull60 `--quantization Q4_K_M`, giữnguyên60IDs10VI50EN/limits/naturalEOS vàguard. FullQ8đãxong/khôngrerun.

NPUquality chưa córunner. ĐãđọcheaderRKLLM1.3.1: Resultchỉtext/token_id/perf,callbackstatesNORMAL/FINISH/ERROR,khôngfinish_reasonfield. Cầnresidentrunnerrawbytes/text/tokenIDs/states,phânbiệtEOSobserved/inferredbelowcap/ambiguousEOSvslimitatcap,khônginventexactstopreason. UTF8fragmentsnênlosslesshexrồighépkhibảncuốikiểmUTF8. Cầnactualpilotđểxácminh,khôngchỉnhdriver; đây làthiếutoolimplementation/observabilitychứchưakếtluậnhardwareblocker. Verifiedscoringnumeric/choice/EM-F1/ROUGE/IFEval vàsubjectivefaithfulnessreview cònthiếu. KhônggọiM3PASS;khônglàmslidestrunggian.

## Cập nhật 15:22 UTC / 22:22 giờ Việt Nam

NPU W8 P512/C640/O128 đã COMPLETED đủ1+5,exit0/countsđúng/RKNPUcard1. MedianTTFT3.6136s/intertoken6.0668tps; wholeprocesspeakRSS3.1272GiB/system4.3690GiB/temp66.538C. ArchiveSHA `1e24be79bc959ce21d26fa70a43e34b9a864ca76ff19898b3e343dd9d06f73c9`,raw+audit+README ở `results/m3_npu_context_20261209/`; `benchmarks/audit_npu_context.py` tái lập rawcallbackcounts/timing/guard/hash. SDKgenerate127 vàcallback128 làhai countersgiữnguyên, khôngsửacho khớp. Pilotnày giữnguyêncho sweep, khôngchạylại.

Đã launchremaining7cases lúc15:19UTC,parentPID1089381, code `/home/orangepi/slm_codex_runs/20261209/m3_npu_code/benchmarks/run_npu_context_sequence.py`, output `/home/orangepi/slm_codex_runs/20261209/m3_npu_context_remaining_v1`, canonical `sequence_receipt.json`,launcherfilecùngtên.launcher.txt. Đang W8 P1024/C1152; thứtự tiếpW8P2048/P4096 rồiG256P512/P1024/P2048/P4096. Mỗi1+5, freshchildout,khôngparallel. Parentlock `/tmp/slm-m3-npu-context.lock`,childsharedlockcũ. Coordinator khôngkillwrapper: SIGTERM/SIGINT chỉyêucầudừngsaucasehiện tạiđãhoàn tất;2testsmới/16selectedregressionđạt. Wrapper/nativecũ/hashkhôngđổi. Launch/sourcehashreceipt `results/m3_preparation_20261209/npu_remaining_launch.json`.

Khônglaunchtrùng/compile/transfer/chạyquality trênboardkhi sequenceactive. Đọcprocess/native vàactualreceipt trướcjobmới. Nếufail/partial giữraw/kiểmcleanup, khôngoverwrite; lựa chọnfreshsubset `--cases W8A8:2048 ...` chỉsaukhiđiềutrarõvàkhôngcònworkload. Khi sequenceCOMPLETED,thuarchive/audit7case, ghépfirstpilotthành8caseđủ rồimớitổnghợpNPUcurve. Full60Q8đãrawauditednhưngchưascore;Q4qualityvàNPUquality cònthiếu, khônggọiM3PASS.

## Cập nhật 14:23 UTC / 21:23 giờ Việt Nam

- FULL60 Q8 CPU đã RAW_COLLECTION_COMPLETED_UNSCORED, đủ60IDs, rawreplayaudit đạt. Commitquality `55e399c` lưu archiveSHA `3f0c022b3eb9412e6e23e4577b460f116e28c50ad66a411b001b04c273299e51`/audit/README ở `results/m3_quality_cpu_20261209/`. 47EOS/13lengthlimit, nativecounts=emittedIDs cả60, cache0/no truncation/đúngsampling. Peakwholelife system5245251584bytes=4.885GiB,temp62.846C. Actualsysfs/profile restoređạt, process962165/962264 đãhết. Không chạy lạiQ8/pilot. Chưa cóqualityscores;13lengthstops giữtrongchấm, khôngloạiđểlàmđẹpđiểm.
- Rubric cần Q4quality so với Q8 nữa. Qualitybranch đãpush `ec41f91`, collector/audit hỗtrợ `--quantization Q4_K_M` pinnedhash, defaultQ8giữnguyên,34selectedtests đạt/Q8rawauditvẫnđạt. CHƯA deploy/run Q4. Khi làm, dùng boardcodedir mới/sourcehashmới,pilottrướcfull60; giữcodedirQ8 f53513f cũ. NPUW8/G256quality vàverifiedscoring cònthiếu.
- Cả2graph4608 đãTRANSFERvàhashverifytrênboard: `/home/orangepi/slm_codex_runs/20261209/m3_hf_model_w8a8_opt0_rk3588.rkllm` và `m3_hf_model_w8a8_g256_opt0_rk3588.rkllm`, hashes giữnhưconversion. StageCOMPLETED; hostsession71827 đãexit/collected. Receipt `results/m3_preparation_20261209/board_staged_graphs.json`.
- Đã ARMcompile/linknativebinaryM3 tại `.../m3_npu_code/m3_token_event_benchmark`, SHA `179466b0215dd1892948766dd9df4819d0eb6a543a211ec2aa4a9e2a28c93edf`, giữM1binary. Compiler g++15.2.0,-O2/-std=c++17,-lrkllmrt/-pthread. Header/source/hashreceipt `native_arm_compile.json`; runtimehashf25e…khớp,actualcard1/renderD129driverRKNPU. Compile thànhcông chưa chứngminhinference.
- Đã launch NPU W8 firstcase/pilotperformance P512/C640/O128,1warm+5measured, parentPID1074989, boardcodedir `.../m3_npu_code/benchmarks`, out `/home/orangepi/slm_codex_runs/20261209/m3_npu_context_w8_p512_v1`, launcherfile `.../m3_npu_context_w8_p512_v1.launcher.txt`, launchreceipt `npu_p512_launch.json`. Đanghash/load/run; đọcconfiguration/process/rawthực,khônglaunchtrùng. Chưa nhậncaseCOMPLETED. Nếucaseđạt, giữnócho sweepvàtiếp7casescònthiếu (W8 P1024/2048/4096;G256 P512/1024/2048/4096), cùnggraph4608/guard/runtime/binary, freshoutmỗi case,khôngchạyđồngthời. Nếupartial/initfail giữraw/kiểmprocesscleanup,rồicóattemptmớicólýdo;khôngđổidriver/khôngcoicompilelàinference.

Không compile/transfer/chạyquality trênboard trongNPUbenchmark. Native cool gate55C trước từnglượt; wrapperguard80C/6.5GBSI,telemetry50ms/ZRAM0.5s/timeout3600s. Wrapper hiện chưa cóSIGTERMfinally chochild nếu bịdừngngoàibấtthường: tránhdừngwrapperđơnlẻ,kiểmownnativeprocess trước mọi jobtiếp;nếucầncoordinatorphải xửlýcleanupcótests trước.

## Cập nhật sau pilot: 12:23 UTC / 19:23 giờ Việt Nam

QualityCPU pilot4IDs đã PILOT_COMPLETED và raw replay audit đạt: EOS cả4, nativecount=emittedIDs, đúnginput/limit/sampling, cache0/no truncation; peakwholelifecycle system4669067264bytes/temp61C. Frequencyprofile và actualsysfs saujob xác nhận restore original. Rawarchive SHA5107891ab69b99aeacfef3b2a0715c0ec364fc1dd4cb3528de49c536472aa1fe +audit/sourcehashes trên qualitybranch commit `385f920` đãpush. Chưa chấm correctness/faithfulness.

Đã launch FULL60 mới (không dùngpilotanswers thay thế): parentPID962165, output `/home/orangepi/slm_codex_runs/20261209/m3_quality_cpu_full_v1`, code/sourcehash không đổi từf53513f, launcherfile `.../m3_quality_cpu_full_v1.launcher.txt`. Đọc actualreceipt/process/telemetry trước khi làm; không chạytrùng. Chờfull60đủ vàcleanup/frequencyrestore, thuarchive/auditall60rồi mới chấmverifiedmetrics. Không compile/transferbigmodels/chạyNPU khifull60đangactive. Cả CPUcontext vàqualitypilot đãcompleted; không chạy lại chúng. M3 cònfullquality/NPUcontext/NPUquality/verifiedscoring.

## Cập nhật 12:20 UTC / 19:20 giờ Việt Nam

- CPU sweep COMPLETED đủ4input×2GGUF, 48lượt gồm40measured. Không chạy lại. Đã thu archive3169319bytes SHA256 `3aecd74417d8d7bb77f79813d3e2e48b96c1af199965fb0ce446e4808681429d`, giữ181rawfiles. Commit `98ab7d1` đã push kèm `benchmarks/audit_cpu_context_sweep.py`, rawarchive, audit/summary/README ở `results/m3_cpu_context_20261209/`. Audit xác minh counts/token-events/TTFT/cores/guard/cache/truncation/frequencyrestore; đây là kiểm tra tái lập nội bộ, chưa externalreview.
- CPU input4096 TTFTmean Q4=315.765s/Q8=210.144s; intertokenTPS2.1749/1.9907. Actualserver n_ctx_slot=768/1280/2304/4352 thay vì requested640/1152/2176/4224; giữ cả hai. RSS không đồng nhất system-used, Q8RSSphi tuyến; không fit thành KV cô lập. Maxwholecase system4.4244GiB dưới6.5GB SI.
- Đã đọc độc lập sysfs khi CPUjob hết/no server trướcqualitypilot: policy0min=max1800000;policy4/6min408000max2256000. Không cójobCPUcontextcònactive; hostsession89818 đãexit/collected.
- QualityCPU pilot4IDs đã deploy/launch lúc12:13UTC, parent951569/server951668, output `/home/orangepi/slm_codex_runs/20261209/m3_quality_cpu_pilot_v1`, code `.../m3_quality_code/benchmarks`, inputs`.../m3_inputs/quality_inputs.jsonl`, warmup`.../performance_prompt.json`256tokens/hashbeba4b8e…. Đến12:20 đangRUNNING, đãxong001/016/031, còn046. Actualraw đãthấyEOS/nativecountdelta0/no truncation/cache0/temperature0/seed42/repeat1.1/ignoreEOSfalse; warmupstoplimit96. Chưa nhậnpilotcompleted/restoration khiprocesscònactive. Đọcactualreceipt; không launchtrùng. Khi4IDđủ/pilotCOMPLETED/cleanuprestored, auditrawrồi mới full60freshout.
- Trong qualitypilot/full đang chạy: không compile/transferlargeNPU/chạyjobkhác trênboard. Cả2graph4608conversion đã xong; NPUcontextinference vẫn chưa có. Tiếp tục NPUvariable-contextcompile/pilot/sweep khi boardrảnh. Không cập nhật slides.

## Cập nhật 11:20 UTC / 18:20 giờ Việt Nam

- G256 context4608 đã COMPLETED exit0. Artifact3929814660bytes, SHA256 `d835f26adfb27ffe162fb0fdc66220a76a915faede51fd991c738a9ce55f02df`, đã đọc hash file thực và đối chiếu manifest/size. Raw receipt/log/manifest và artifact verification ở `results/m3_npu_graphs_20261209/w8a8_g256_ctx4608/`. Không chạy lại conversion. Host peakRSS15736717312bytes, minavailable33562624bytes, maxswap3724201984bytes: dùng gần hết RAM/swap mặc định nhưng job hoàn tất, không có thay đổi cấu hình swap. Chưa có NPU inference cho cả hai graph4608.
- CPU input4096 đang Q8, đã có5records (1warmup+4measured); chưa có sixthrecord/whole-sweep completion. Temp64.692C, min/maxpolicy0=1200000, policy4/6max1200000 tại lần đọc; đây là cap đang áp dụng, chưa nên restore khi job còn active. Chờ receiptCOMPLETED/process hết, kiểm restoration rồi thu toàn bộ raw và audit.
- Quality branch đã push `f53513f`: residentCPUcollector `benchmarks/collect_cpu_quality.py`, full-lifecycle guard50ms/ZRAM0.5s, sharedlock, ownserver, pinnedQ8/server/inputs, peritemtokenizercheck, rawanswers/events, naturalEOS, freshattempt, frequencyfinally+independentreadback. Selected33tests đạt, CLIhelp đạt. CHƯA deploy/run thực. Cần pilot4IDs (eval_001,016,031,046) sau khi board rảnh, dùng warmup256 riêng, kiểm finalstop/countschema trước full60. Không công bố score hay M3PASS từ hosttests. Xem plan trên qualitybranch.

Trạng thái ở đoạn cập nhật mới nhất có ưu tiên; các mục RUNNING cũ bên dưới là lịch sử launch.

## Cập nhật 10:21 UTC / 17:21 giờ Việt Nam

- CPU sweep vẫn RUNNING: input512,1024,2048 đều COMPLETED (Q4/Q8,1+5 mỗi cấu hình); input4096 đang chạy Q4. Parent901555,child920419. Chưa tổng hợp/nhận toàn sweep hoàn thành. Board MemAvailable4679MiB tại lần kiểm tra; không thêm tải trên board.
- W8A8 context4608 đã COMPLETED, exit0, artifact3757301708bytes, SHA256 `18fb375c37e5973b1b61082071875fe255351e157112820b670b8b046dbfb16d`. Đã kiểm hash artifact và lưu receipt/log/manifest ở `results/m3_npu_graphs_20261209/w8a8_ctx4608/converted/`. Chưa deploy hay chạy inference.
- G256 context4608 đã bắt đầu sau W8 kết thúc, outputWSL `/home/qnhat/.local/share/slm-edge-runs/20261209/pinned_w8a8_g256_ctx4608_3b`, wrapperPID36670/child72280, hostsession27114. Receipt còn RUNNING. WSL available599MiB, swap124MiB tại10:21UTC; guard đang hoạt động, không tạo swap mới hoặc chạy conversion khác.
- NPU variable-context source/header/Python wrapper đã push `9a44c90`; 37 tests ở suite trước đạt. Host parser6cases và fullC++ syntax-only với header SDK đạt; chưa compile/link ARM hay đo NPU. SourceM1 giữ nguyên; binaryM3 phải tên/hash riêng, đợi CPU sweep xong.
- Quality pipeline có worktree riêng `C:/Users/ADMIN/.codex/worktrees/slm-m3-quality/edge-slm-research`, nhánh `feat/m3-quality-collection`, đã push `053695b`. Request/SSE contract có9tests, selected regression29tests đạt. Xem `docs/m3_quality_collection_plan.md` ở nhánh đó. Chưa có resident collector hoàn chỉnh, real-stream pilot, rawquality hoặc scores. Cần tiếp tục implement runner rồi kiểm actualEOS/stop/counts; không gọi synthetic fixtures là xác minh inference.

Các mục RUNNING bên dưới là launch checkpoint trước cập nhật này; dùng trạng thái mới ở trên và actualprocess/receipt khi tiếp tục. Không khởi chạy lại W8 conversion đã hoàn tất.

Lịch M3 đang ACTIVE: cbe294bb-5b61-43bc-a258-921daa3a5a9f, mỗi giờ trong chat hiện tại; đã kiểm tra config persisted và targetchat. Lịch M1/M2 cũ b44da5c5… đã được API xác nhận deleted ở lượt mới này; không dùng lại lịch cũ hoặc tạo lịch trùng. Xem automation_receipt.json.

## Người dùng đã yêu cầu tiếp tục sau M1/M2

Tiếp tục M3, không chạy lại baseline M1/M2 và không sửa slides theo từng kết quả trung gian. Branch `feat/m3-context-quality`, worktree `C:/Users/ADMIN/.codex/worktrees/slm-m3-context/edge-slm-research`, commit82b0c58 đã push.34tests đạt. M1/M2 và báo cáo16trang/PR7 giữ nguyên; sửa mô tả cooldown bằng erratum419fea6: cảCPU/NPU có gate<55C từnglượt. Raw metrics không đổi. Các snapshot ngay saugate có thể >55C do lấy mẫu sau khi compute bắt đầu; không dùng nearestsample để suy chính xác thời điểm gate.

## CPU context sweep đang RUNNING — không chạy trùng

Board SSHorangepi@100.115.216.86, jobparentPID901555, childđầu901558. Hostsession89818 chỉ tham khảo; actualprocess vàreceipt mới là nguồn trạng thái. Code ở `/home/orangepi/slm_codex_runs/20261209/m3_context_code/benchmarks/`; inputs ở`.../m3_inputs/`; output `/home/orangepi/slm_codex_runs/20261209/m3_cpu_context_v1`. Đọc `sweep_receipt.json`, từng `input_<P>.console.txt`, raw `<input_P>/<Q4_K_M|Q8_0>/` và ambientJSONL. Launcher nohup có lockparent `/tmp/slm-m3-cpu-sweep.lock`; từng child giữ shared `/tmp/slm-research-benchmark.lock`.

Đề cương gốc gọi các mốc là TOKEN ĐẦU VÀO, nên P=512/1024/2048/4096 gồmChatML. Output128 được dành thêm: runtimecontextC=640/1152/2176/4224. Không cắt prompt xuốngC−128 để vẫn gọi làinput4096. Prompt synthetic chỉ đo performance/memory, không phảiquality/retrievaltest. Tokenizerlocal đãhash, vòngdecode/encodekhớp vàserverretokenizationkiểmđộc lập. SourceQwen3B/revisioncũ, haiGGUFhashcũ. T8/TB8,strict0–7,cap1200000kHz,poll0,1warmup+5measured từngGGUF/mốc. Timeoutrequest1800s choinput4K; không dùngtimeout180s cũ. Guard80C/6500000000bytes, before-each-run cooldown55C.

M3 thêm swapbytes mỗi50ms,ZRAM0mm_stat khoảng0.5s trongrun,ambientwholecase1s gồmload/cooldown. Tách logical/compressed/physical. Không gọi systemRAM slope là KV được cô lập; payloadFP16theory36KiB/token, allocator/contextcapacity vàsystemnoise phải phân biệt. Vẫn cần xác minhactualcachetype/backendallocation trước kết luận riêngKV. Sau mỗiinputcase, wrapper hoàn nguyênfrequency; phải đọcprofile/sysfs saujob, không chỉ tinfinally. Đừng compile/chạy NPU hoặc SHA model lớn trênboard khiCPU đang benchmark.

Smoke thực tếinput512 Q4 đã cówarmup+ít nhất1measured, đúng512input/128output/8cores, nhiệt khoảng60–62C. Chưa công bố sweep hoàn tất hoặc fitcurves trước khi đủcả4mốc/haiGGUF. Outputfolderexisting/partial phải giữ; nếu lỗi, điều tra và dùngattemptmới córunIDriêng, không ghiđè hay retrytrùng. OuterreceiptFAILED/INCOMPLETE có thể cònchildcleanup; kiểmprocess trước xử lý.

## Host NPU graph lớn đang RUNNING — không chạy trùng

WSLoutput `/home/qnhat/.local/share/slm-edge-runs/20261209/pinned_w8a8_ctx4608_3b`; env`/home/qnhat/.local/share/slm-edge-runs/20261209/rkllm-env`. Hostsession73304, đọc actualreceipt/process/log. Wrapper có--max-context được kiểm thử; so command gốc chỉ đổi2048→4608, giữdtypeW8A8,calibration24,hybrid0,opt0,3NPUcores,toolkit1.3.1/sourcehash. CPU vẫn tựfloat32. SwapWSLdefault4GiB, không tạo thêm swap hay đổidriver/.wslconfig/ZRAM. GuardRAM được giữ. KiểmRAMWindows/WSL trước các conversion tiếp theo; không dừng workloadkhông rõ.

Maxgraph4608 để dành choinput4096+output128; artifactM1/M2max2048 không đủ mốcP2048+128/4096+128. KhiCOMPLETED thuconvertedreceipt/rawlog/manifest/hash vàoresultsM3 riêng. Chỉ sau khiW8jobkếtthúc, đủRAM và khôngjobtrùng mới convertG256max4608 vàooutmới; không chạy hai conversion cùnglúc. Không nhận compile thành công là inference thành công. Giữ artifactsM1/M2, deploy tên riêng sauCPU boardrảnh. Chuẩn bịNPUrunner mới choP/C/output; hiệnbinarytoken_event_benchmark cũhardcode256/512/128, không dùng nó giảđoM3. Cần sửa cótests, compile khiCPUjobđãxong,giữbinary/hashriêng,guard/deviceRKNPU,1+5lượt vàcountsđúng từngP.

## Chất lượng: đã chuẩn bị, CHƯA chạy/chấm

`datasets/m3_inputs_20261209/quality_inputs.jsonl`,60IDs,15/nhóm; datasetnguồnprimarymix10VI/50EN hashff0328f5… đãkhóa. Không tựđổi sangbản60EN. Prompts chỉ lấyitemprompt,khôngđưa reference/gold vào input. Maxinput320,maxinput+target448, vì vậyquality hiệncó thểdùngruntime512 vàhaiartifactNPU2048 gốc đãđượcverify; không cần chờlargegraph để chạyquality. RespectEOS choquality, giới hạnoutputtheoitem(96/128/160/256), không épignoreEOS128 của performance. Cầnrunner resident thu rawtext/token IDs/stopreason,giữ samplinggreedy/repeat1.1 vàhash/tokenizer/model; chưa córunnerqualityđãkiểmchứng trong nhánh này.

Rubric có numeric/choice/EM-F1/ROUGE/IFEval vàopenresponse1–10. Chỉ chấm metrics được implement/verify; không invent MTBench/faithfulness/hallucination scores. Phầnchủquan cầnmethodjudge rõ,rawrationale vàlabel provisional khi chưa độc lậpreview. Corpus là bộ60câu nhỏ/shortdocument, không đại diện toànkhả năng3B; không tựthay dataset/gold đểlàmđẹp điểm. XSumgold có thể nêuentity ngoài passage, nênfaithfulness dựa trênpassagekhôngchỉgold. Chuẩn bịchấm sau rawcollection,không gọiM3hoànthành khi mới cópromptfiles.

## Tự tiếp tục

Người dùng đã yêu cầu từ đầu tựchờquota/RAM và tiếp tục; kiểm get_usage_limits nếu có,khôngresetcredits/muaquota. Chỉ báo materialcompletion/failure/actionneeded, healthyRUNNING thìquiet. Tiếp tục context+rawquality trên cácnhánh riêng, test/commit/push; không cậpnhật slidesliêntục. KhiđủM3evidence, tổnghợp hạnchếvà planM4; nếugrade/hardwarebịblockerkhônggiảiquyếtđượctrongphạmvi thìlưu rõ vàbáo, khôngloopvôhạn. Stopautomation khiđợtM3đãcókếtquảbàn giaohoặcblockerđãđượcđiềutrahữuích; khôngđánhdấuM3PASSchỉvìhếtquota.
