#pragma once
#include <stdexcept>
#include <string>

struct BenchmarkShape { int input=256,context=512,output=128; };

inline int bounded_token_count(const char* value) {
    std::string text(value);std::size_t consumed=0;
    long long number=std::stoll(text,&consumed);
    if(consumed!=text.size() || number<1 || number>32768)
        throw std::invalid_argument("Invalid token count");
    return static_cast<int>(number);
}

inline BenchmarkShape parse_shape(int argc,char**argv) {
    BenchmarkShape shape;
    if(argc==7)shape={bounded_token_count(argv[4]),bounded_token_count(argv[5]),bounded_token_count(argv[6])};
    else if(argc!=4)throw std::invalid_argument("Need model tokens output [input context output_tokens]");
    if(static_cast<long long>(shape.input)+shape.output>shape.context)
        throw std::invalid_argument("Input plus output exceeds runtime context");
    return shape;
}
