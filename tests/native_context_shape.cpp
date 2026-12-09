#include "benchmark_shape.h"
#include <iostream>
int main(int argc,char**argv) {
    try {
        auto shape=parse_shape(argc,argv);
        std::cout<<shape.input<<","<<shape.context<<","<<shape.output<<"\n";
        return 0;
    } catch(const std::exception&e) { std::cerr<<e.what()<<"\n"; return 2; }
}
