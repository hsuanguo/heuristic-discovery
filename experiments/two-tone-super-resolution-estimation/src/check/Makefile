CXXFLAGS=-std=c++17 -O3 -march=native -fno-fast-math
all: profile.so limits.so test
profile.so: profile.cpp
	$(CXX) $(CXXFLAGS) -shared -fPIC $< -o $@
limits.so: limits.cpp profile.cpp overlap.hpp
	$(CXX) $(CXXFLAGS) -shared -fPIC $< -o $@
test: test.cpp overlap.hpp
	$(CXX) $(CXXFLAGS) $< -o $@
