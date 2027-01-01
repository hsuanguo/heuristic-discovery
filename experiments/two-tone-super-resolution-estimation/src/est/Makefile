.DEFAULT_GOAL := lab
lab: all free.so disk.so previous.so
profile.so: profile.cpp
	g++ -std=c++17 -fPIC -shared -Ofast -march=native -mprefer-vector-width=512 -fopenmp-simd $< -o $@
integral.so: integral.cpp profile.cpp
	g++ -std=c++17 -fPIC -shared -Ofast -march=native $< -o $@
multi.so: multi.cpp
	g++ -std=c++17 -fPIC -shared -Ofast -march=native -mprefer-vector-width=512 -fopenmp-simd $< -o $@
all: profile.so integral.so multi.so
free.so: free.cpp profile.cpp
	g++ -std=c++17 -fPIC -shared -Ofast -march=native $< -o $@
disk.so: disk.cpp profile.cpp
	g++ -std=c++17 -fPIC -shared -Ofast -march=native $< -o $@
previous.so: previous.cpp profile.cpp
	g++ -std=c++17 -fPIC -shared -Ofast -march=native $< -o $@
