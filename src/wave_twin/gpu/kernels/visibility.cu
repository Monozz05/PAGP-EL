// One thread per segment/triangle pair. Triangle coordinates are SoA for
// coalesced neighbouring triangle loads. No fast math or floating atomics.
// Output 0 = certified miss, 1 = potential hit, 2 = resolve using CPU reference.
// Positive/ambiguous pairs are deliberately resolved in canonical CPU order.
extern "C" __global__ void visibility_pairs(
    const double* triangles, const double* segments, unsigned char* flags,
    const int nt, const int ns) {
  const long long count = (long long)nt * ns;
  for (long long id = (long long)blockIdx.x * blockDim.x + threadIdx.x;
       id < count; id += (long long)blockDim.x * gridDim.x) {
    const int ti = id % nt, si = id / nt;
    double a[3], d[3], v0[3], e1[3], e2[3], n[3], h[3], q[3], c[3];
    double lo=0, hi=1, d2=0;
    bool finite=true, nearbox=false;
    for(int k=0;k<3;k++) {
      a[k]=segments[si*6+k]; d[k]=segments[si*6+3+k]-a[k];
      v0[k]=triangles[k*nt+ti];
      double v1=triangles[(3+k)*nt+ti], v2=triangles[(6+k)*nt+ti];
      e1[k]=v1-v0[k]; e2[k]=v2-v0[k];
      finite &= isfinite(a[k]) && isfinite(d[k]) && isfinite(v0[k]) && isfinite(v1) && isfinite(v2);
      double low=fmin(v0[k],fmin(v1,v2))-1e-7;
      double high=fmax(v0[k],fmax(v1,v2))+1e-7;
      // Expanded ambiguity halo prevents GPU roundoff excluding CPU candidates.
      if(fabs(d[k])<1e-14) {
        if(a[k]<low-1e-10 || a[k]>high+1e-10) hi=-1;
        if(fabs(a[k]-low)<1e-10 || fabs(a[k]-high)<1e-10) nearbox=true;
      } else {
        double x=(low-a[k])/d[k], y=(high-a[k])/d[k];
        lo=fmax(lo,fmin(x,y)); hi=fmin(hi,fmax(x,y));
      }
      d2+=d[k]*d[k]; q[k]=a[k]-v0[k];
    }
    if(!finite) {flags[id]=2; continue;}
    if(lo>hi+1e-10) {flags[id]=0;continue;}
    if(nearbox || fabs(lo-hi)<1e-10) {flags[id]=2;continue;}
    for(int k=0;k<3;k++) {
      int j=(k+1)%3,l=(k+2)%3;
      n[k]=e1[j]*e2[l]-e1[l]*e2[j];
      h[k]=d[j]*e2[l]-d[l]*e2[j];
      c[k]=q[j]*e1[l]-q[l]*e1[j];
    }
    double norm=sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]);
    double det=e1[0]*h[0]+e1[1]*h[1]+e1[2]*h[2];
    // Wider resolution band, never a weakened acceptance tolerance.
    if(norm<1e-11 || fabs(det)<1e-10*norm*fmax(sqrt(d2),1.0)) {flags[id]=2;continue;}
    double u=(q[0]*h[0]+q[1]*h[1]+q[2]*h[2])/det;
    double v=(d[0]*c[0]+d[1]*c[1]+d[2]*c[2])/det;
    double t=(e2[0]*c[0]+e2[1]*c[1]+e2[2]*c[2])/det;
    if(!isfinite(u)||!isfinite(v)||!isfinite(t)) {flags[id]=2;continue;}
    flags[id]=(u < -1e-8 || v < -1e-8 || u+v > 1+1e-8 || t < -1e-8 || t > 1+1e-8)?0:1;
  }
}
