CXXFLAGS=-O3 -march=native -std=c++17 -fno-math-errno -ffp-contract=off
all: fit.so arc.so mc.so
mc.so: arc.cpp fit.cpp
arc.so: fit.cpp
%.so: %.cpp
	$(CXX) $(CXXFLAGS) -fPIC -shared $< -o $@
