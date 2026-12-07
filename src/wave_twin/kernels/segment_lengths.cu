// Compatibility kernel: one Euclidean segment length per thread, double precision.
// No radio propagation or speedup claim is made by this kernel.
extern "C" __global__
void segment_lengths(const double* start, const double* end, double* out, int count) {
    int i = blockDim.x * blockIdx.x + threadIdx.x;
    if (i >= count) return;
    double x = end[3*i] - start[3*i];
    double y = end[3*i+1] - start[3*i+1];
    double z = end[3*i+2] - start[3*i+2];
    out[i] = sqrt(x*x + y*y + z*z);
}

