grid.so: grid.cpp
	g++ -std=c++17 -fPIC -shared -Ofast -march=native -mprefer-vector-width=512 -fopenmp-simd $< -o $@
ablate.so: grid.cpp
	sed 's@/(h\*h\*q\*(1.+e8(.24/q)))@/(h*h)@' grid.cpp | g++ -x c++ -std=c++17 -fPIC -shared -Ofast -march=native -mprefer-vector-width=512 -fopenmp-simd - -o $@
