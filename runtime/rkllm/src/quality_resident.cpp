// Resident natural-EOS quality collector. Raw callback bytes are hex, never lossy UTF8 replacement.
#include <cstddef>
#include "rkllm.h"
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include <cctype>
using Clock=std::chrono::steady_clock;
struct Item {std::string id,path;int input,limit;};
struct Run {Clock::time_point start;std::ofstream events;int count=0;bool error=false,finished=false;RKLLMPerfStat perf{};};
static std::string hex(const char* text) {
    static const char* digits="0123456789abcdef";std::string out;
    if(text)for(const unsigned char* p=reinterpret_cast<const unsigned char*>(text);*p;++p){out+=digits[*p>>4];out+=digits[*p&15];}
    return out;
}
static int callback(RKLLMResult* result,void* userdata,LLMCallState state) {
    auto* run=static_cast<Run*>(userdata);if(!run)return 0;
    bool token_state=state==RKLLM_RUN_NORMAL||state==RKLLM_RUN_WAITING;
    int id=token_state&&result?result->token_id:-1;
    const char* text=token_state&&result?result->text:nullptr;
    double ms=std::chrono::duration<double,std::milli>(Clock::now()-run->start).count();
    run->events<<std::setprecision(12)<<"{\"state\":"<<int(state)<<",\"token_id\":"<<id
        <<",\"text_hex\":\""<<hex(text)<<"\",\"arrival_ms\":"<<ms<<"}\n";run->events.flush();
    if(state==RKLLM_RUN_NORMAL&&id>=0)++run->count;
    if(state==RKLLM_RUN_ERROR)run->error=true;
    if(state==RKLLM_RUN_FINISH){run->finished=true;if(result)run->perf=result->perf;}
    return 0;
}
static void cool(){
    auto start=Clock::now();
    for(;;){std::ifstream f("/sys/class/thermal/thermal_zone0/temp");double t=-1;f>>t;
        if(t<0)throw std::runtime_error("Temperature unavailable");if(t<55000)return;
        if(Clock::now()-start>std::chrono::seconds(300))throw std::runtime_error("Cooldown timeout");
        std::this_thread::sleep_for(std::chrono::seconds(1));}
}
static std::vector<Item> read_manifest(const char* path){
    std::ifstream f(path);if(!f)throw std::runtime_error("Missing manifest");
    std::vector<Item> items;std::set<std::string> seen;std::string line;
    while(std::getline(f,line)){std::istringstream row(line);Item x;std::string extra;
        if(!(row>>x.id>>x.input>>x.limit>>x.path)||(row>>extra))throw std::runtime_error("Malformed manifest");
        if(x.id.empty()||!seen.insert(x.id).second)throw std::runtime_error("Duplicate ID");
        for(unsigned char c:x.id)if(!std::isalnum(c)&&c!='_')throw std::runtime_error("Unsafe ID");
        if(x.input<=0||x.input+x.limit>512||(x.limit!=96&&x.limit!=128&&x.limit!=160&&x.limit!=256))throw std::runtime_error("Invalid shape");
        items.push_back(x);}
    if(items.empty()||items.front().id!="warmup")throw std::runtime_error("Separate warmup required");return items;
}
int main(int argc,char** argv){
    if(argc!=4)return 2;LLMHandle handle=nullptr;
    try{
        auto items=read_manifest(argv[2]);cool();RKLLMParam param=rkllm_createDefaultParam();
        param.model_path=argv[1];param.max_context_len=512;param.max_new_tokens=256;
        param.top_k=1;param.top_p=1;param.temperature=0;param.repeat_penalty=1.1;
        param.frequency_penalty=0;param.presence_penalty=0;param.mirostat=0;
        param.ignore_eos_token=false;param.skip_special_token=false;param.is_async=false;param.extend_param.embed_flash=1;
        RKLLMCallback callbacks{};callbacks.result_callback=callback;
        if(rkllm_init(&handle,&param,&callbacks)!=0)throw std::runtime_error("Init failed");
        if(rkllm_set_chat_template(handle,"","","")!=0)throw std::runtime_error("Template reset failed");
        std::ofstream records(std::string(argv[3])+"/native_results.jsonl");if(!records)throw std::runtime_error("Cannot write results");
        for(const auto& item:items){
            std::ifstream f(item.path);std::vector<int32_t> tokens;int32_t value;
            while(f>>value){if(value<0)throw std::runtime_error("Negative token");tokens.push_back(value);}
            if(!f.eof()||tokens.size()!=static_cast<size_t>(item.input))throw std::runtime_error("Input mismatch");
            cool();if(rkllm_clear_kv_cache(handle,0,nullptr,nullptr)!=0)throw std::runtime_error("KV clear failed");
            Run run;run.events.open(std::string(argv[3])+"/"+item.id+".events.jsonl");if(!run.events)throw std::runtime_error("Cannot write events");
            RKLLMInput input{};input.role="user";input.input_type=RKLLM_INPUT_TOKEN;
            input.token_input.input_ids=tokens.data();input.token_input.n_tokens=tokens.size();
            RKLLMInferParam infer{};infer.mode=RKLLM_INFER_GENERATE;infer.keep_history=0;infer.max_new_tokens=item.limit;
            run.start=Clock::now();int ret=rkllm_run(handle,&input,&infer,&run);
            double wall=std::chrono::duration<double,std::milli>(Clock::now()-run.start).count();
            records<<std::setprecision(12)<<"{\"id\":\""<<item.id<<"\",\"input_tokens\":"<<item.input<<",\"output_limit\":"<<item.limit
              <<",\"return_code\":"<<ret<<",\"finished\":"<<(run.finished?"true":"false")<<",\"error\":"<<(run.error?"true":"false")
              <<",\"callback_tokens\":"<<run.count<<",\"prefill_tokens\":"<<run.perf.prefill_tokens<<",\"generate_tokens\":"<<run.perf.generate_tokens
              <<",\"prefill_ms\":"<<run.perf.prefill_time_ms<<",\"generate_ms\":"<<run.perf.generate_time_ms<<",\"wall_ms\":"<<wall<<"}\n";records.flush();
            if(ret||run.error||!run.finished||run.perf.prefill_tokens!=item.input||run.count>item.limit)throw std::runtime_error("Native item incomplete");
        }
        rkllm_destroy(handle);return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<"\n";if(handle)rkllm_destroy(handle);return 3;}
}
