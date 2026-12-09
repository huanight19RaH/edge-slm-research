// Project-authored benchmark using the repository's RKLLM 1.3.1 public header.
// M3 variable input/context/output. Defaults preserve the M1 shape. No quality scoring.
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include "rkllm.h"
#include "benchmark_shape.h"

using Clock = std::chrono::steady_clock;
struct Run {
    Clock::time_point started;
    std::ofstream events;
    int count=0;
    double first_ms=-1, last_ms=-1;
    bool error=false;
    RKLLMPerfStat perf{};
};

static double elapsed(Clock::time_point start) {
    return std::chrono::duration<double,std::milli>(Clock::now()-start).count();
}

static int callback(RKLLMResult *result,void *userdata,LLMCallState state) {
    auto *run=static_cast<Run*>(userdata);
    if (!run) return 0;
    const double now=elapsed(run->started);
    if (state==RKLLM_RUN_ERROR) run->error=true;
    if (state==RKLLM_RUN_NORMAL && result && result->token_id>=0) {
        if (!run->count) run->first_ms=now;
        run->last_ms=now;
        ++run->count;
        run->events << "{\"arrival_ms\":" << now << ",\"token_id\":" << result->token_id << "}\n";
        run->events.flush();
    }
    if (state==RKLLM_RUN_FINISH && result) run->perf=result->perf;
    return 0;
}

static double thermal() {
    std::ifstream input("/sys/class/thermal/thermal_zone0/temp");
    double value=-1;
    input >> value;
    if (value<0) throw std::runtime_error("Temperature unavailable");
    return value/1000;
}

static void cool() {
    const auto start=Clock::now();
    while (thermal()>=55) {
        if (elapsed(start)>300000) throw std::runtime_error("Cooldown gate timeout");
        std::this_thread::sleep_for(std::chrono::seconds(2));
    }
}

int main(int argc,char **argv) {
    BenchmarkShape shape;
    try { shape=parse_shape(argc,argv); }
    catch(const std::exception& error) { std::cerr<<error.what()<<"\n";return 2; }
    std::vector<int32_t> tokens;
    std::ifstream source(argv[2]);
    int32_t token;
    while (source >> token) tokens.push_back(token);
    if (!source.eof() || tokens.size()!=static_cast<std::size_t>(shape.input)) { std::cerr<<"Input token count mismatch\n";return 2; }
    cool();
    RKLLMParam param=rkllm_createDefaultParam();
    param.model_path=argv[1];
    param.max_context_len=shape.context;
    param.max_new_tokens=shape.output;
    param.top_k=1;
    param.top_p=1;
    param.temperature=0;
    param.repeat_penalty=1.1;
    param.frequency_penalty=0;
    param.presence_penalty=0;
    param.ignore_eos_token=true;
    param.skip_special_token=false;
    param.is_async=false;
    param.extend_param.embed_flash=1;
    LLMHandle handle=nullptr;
    RKLLMCallback callbacks{};
    callbacks.result_callback=callback;
    if (rkllm_init(&handle,&param,&callbacks)!=0) return 3;
    if (rkllm_set_chat_template(handle,"","","")!=0) { rkllm_destroy(handle); return 3; }
    RKLLMInput input{};
    input.role="user";
    input.input_type=RKLLM_INPUT_TOKEN;
    input.token_input.input_ids=tokens.data();
    input.token_input.n_tokens=tokens.size();
    RKLLMInferParam inference{};
    inference.mode=RKLLM_INFER_GENERATE;
    inference.keep_history=0;
    inference.max_new_tokens=shape.output;
    std::ofstream summary(std::string(argv[3])+"/runs.jsonl");
    for (int index=0;index<6;++index) {
        cool();
        if (rkllm_clear_kv_cache(handle,0,nullptr,nullptr)!=0) { rkllm_destroy(handle); return 4; }
        Run run;
        run.events.open(std::string(argv[3])+"/events-"+std::to_string(index)+".jsonl");
        const double start_unix_ms=std::chrono::duration<double,std::milli>(
            std::chrono::system_clock::now().time_since_epoch()).count();
        run.started=Clock::now();
        const int ret=rkllm_run(handle,&input,&inference,&run);
        const double wall=elapsed(run.started);
        const bool valid=ret==0 && !run.error && run.count==shape.output && run.perf.prefill_tokens==shape.input;
        summary << std::setprecision(12)
                << "{\"index\":" << index << ",\"is_warmup\":" << (index==0?"true":"false")
                << ",\"ok\":" << (valid?"true":"false") << ",\"return_code\":" << ret
                << ",\"ttft_ms\":" << run.first_ms << ",\"wall_ms\":" << wall
                << ",\"start_unix_ms\":" << start_unix_ms
                << ",\"callback_tokens\":" << run.count
                << ",\"intertoken_tps\":" << ((run.count>1 && run.last_ms>run.first_ms)?(run.count-1)*1000/(run.last_ms-run.first_ms):0)
                << ",\"prefill_tokens\":" << run.perf.prefill_tokens
                << ",\"prefill_ms\":" << run.perf.prefill_time_ms
                << ",\"generate_tokens\":" << run.perf.generate_tokens
                << ",\"generate_ms\":" << run.perf.generate_time_ms
                << ",\"vendor_memory_mb\":" << run.perf.memory_usage_mb << "}\n";
        summary.flush();
        if (!valid) { rkllm_destroy(handle); return 5; }
    }
    rkllm_destroy(handle);
    return 0;
}
