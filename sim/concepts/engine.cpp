// Point-scatterer pulse-echo engine: channel data synthesis, delay-and-sum imaging, river-bed line of sight.
#include <algorithm>
#include <cmath>
#include <complex>
#include <vector>
using cf = std::complex<float>;
static inline double sinc(double x) { return std::fabs(x) < 1e-6 ? 1.0 : std::sin(x) / x; }
static void fast_rot(double ph, float &c, float &s) { c = (float)std::cos(ph); s = (float)std::sin(ph); }

extern "C" {
// Aperture a has sub-points sub[off[a]..off[a+1]), each: x y z nx ny nz ux uy uz w h (v = n x u). Returns the
// complex field weight P and the centre distance for each scatterer.
void aperture_field(int n, const double *s, int na, const int *off, const double *sub, double k, double alpha_np,
                    float *P /*na*n*2*/, float *dist /*na*n*/) {
  for (int a = 0; a < na; a++) {
    double cx = 0, cy = 0, cz = 0; int m = off[a + 1] - off[a];
    for (int q = off[a]; q < off[a + 1]; q++) { cx += sub[11*q]; cy += sub[11*q+1]; cz += sub[11*q+2]; }
    cx /= m; cy /= m; cz /= m;
    for (int i = 0; i < n; i++) {
      double dx = s[3*i]-cx, dy = s[3*i+1]-cy, dz = s[3*i+2]-cz, rc = std::sqrt(dx*dx+dy*dy+dz*dz);
      double re = 0, im = 0;
      for (int q = off[a]; q < off[a + 1]; q++) {
        const double *e = sub + 11*q;
        double x = s[3*i]-e[0], y = s[3*i+1]-e[1], z = s[3*i+2]-e[2], r = std::sqrt(x*x+y*y+z*z);
        double cn = (x*e[3]+y*e[4]+z*e[5])/r; if (cn <= 0) continue;
        double su = (x*e[6]+y*e[7]+z*e[8])/r;
        double vx = e[4]*e[8]-e[5]*e[7], vy = e[5]*e[6]-e[3]*e[8], vz = e[3]*e[7]-e[4]*e[6];
        double sv = (x*vx+y*vy+z*vz)/r;
        double g = sinc(0.5*k*e[9]*su)*sinc(0.5*k*e[10]*sv)*std::sqrt(cn);
        double ph = -k*(r-rc); re += g*std::cos(ph); im += g*std::sin(ph);
      }
      double sc = std::exp(-alpha_np*rc)/(rc*m), cp = std::cos(k*rc), sp = -std::sin(k*rc), r2 = re*cp-im*sp; im = re*sp+im*cp; re = r2;
      P[2*((size_t)a*n+i)] = (float)(re*sc); P[2*((size_t)a*n+i)+1] = (float)(im*sc); dist[(size_t)a*n+i] = (float)rc;
    }
  }
}
// data[t][r][nr]: sampled at two-way range/2 = r0 + j*dr, Gaussian envelope sigma (m, in range/2)
void synth(int n, const float *amp, int nt, int nr, const float *Pt, const float *dt, const float *Pr, const float *dR,
           double, double r0, double dr, int ns, double sigma, float *data) {
  const int hw = (int)std::ceil(2.5*sigma/dr), W = 2*hw+2, B = 32; std::vector<float> env(B*W);
  for (int b = 0; b < B; b++) for (int j = 0; j < W; j++) { double u = (j-hw-(b+.5)/B)*dr/sigma; env[b*W+j] = (float)std::exp(-.5*u*u); }
  for (int i = 0; i < n; i++) {
    cf a(amp[2*i], amp[2*i+1]); if (std::norm(a) == 0) continue;
    for (int t = 0; t < nt; t++) {
      size_t ti = (size_t)t*n+i; cf at = a*cf(Pt[2*ti], Pt[2*ti+1]); if (std::norm(at) < 1e-17f) continue;
      for (int r = 0; r < nr; r++) {
        size_t ri = (size_t)r*n+i; float p = (float)((0.5*((double)dt[ti]+dR[ri])-r0)/dr); int j0 = (int)std::floor(p);
        if (j0 < hw || j0 >= ns-hw-2) continue;
        cf v = at*cf(Pr[2*ri], Pr[2*ri+1]); const float *w = &env[std::min(B-1, (int)((p-j0)*B))*W]; float *d = data+2*(((size_t)t*nr+r)*ns+j0-hw);
        float vr = v.real(), vi = v.imag(); for (int j = 0; j < W; j++) { d[2*j] += w[j]*vr; d[2*j+1] += w[j]*vi; }
      }
    }
  }
}
// Delay-and-sum at np pixels (x y z), element centres ct, cr, weights wt, wr.
void das(int np, const double *pix, int nt, int nr, const double *ct, const double *cr, const float *wt, const float *wr,
         double k, double r0, double dr, int ns, const float *data, float *out) {
  std::vector<float> R(nr+nt), Cs(nr+nt), Sn(nr+nt), ex(nr+nt), ey(nr+nt), ez(nr+nt); const float kf = (float)k, idr = (float)(1/dr), r0f = (float)r0;
  for (int r = 0; r < nr+nt; r++) { const double *c = r < nr ? cr+3*r : ct+3*(r-nr); ex[r] = (float)(c[0]-ct[0]); ey[r] = (float)(c[1]-ct[1]); ez[r] = (float)(c[2]-ct[2]); }
  for (int p = 0; p < np; p++) {
    float x = (float)(pix[3*p]-ct[0]), y = (float)(pix[3*p+1]-ct[1]), z = (float)(pix[3*p+2]-ct[2]); float ore = 0, oim = 0;
    for (int r = 0; r < nr+nt; r++) { float a = x-ex[r], b = y-ey[r], c = z-ez[r]; R[r] = std::sqrt(a*a+b*b+c*c); }
    for (int r = 0; r < nr+nt; r++) Cs[r] = cosf(kf*R[r]);
    for (int r = 0; r < nr+nt; r++) Sn[r] = sinf(kf*R[r]);
    for (int t = 0; t < nt; t++) {
      float tre = 0, tim = 0, dt = R[nr+t];
      for (int r = 0; r < nr; r++) {
        float q = (.5f*(dt+R[r])-r0f)*idr; int j = (int)q; if (q < 0 || j >= ns-1) continue; float f = q-j;
        const float *D = data+2*(((size_t)t*nr+r)*ns+j); float re = (1-f)*D[0]+f*D[2], im = (1-f)*D[1]+f*D[3];
        tre += wr[r]*(re*Cs[r]-im*Sn[r]); tim += wr[r]*(re*Sn[r]+im*Cs[r]);
      }
      ore += wt[t]*(tre*Cs[nr+t]-tim*Sn[nr+t]); oim += wt[t]*(tre*Sn[nr+t]+tim*Cs[nr+t]);
    }
    out[2*p] = ore; out[2*p+1] = oim;
  }
}
// For each of q profiles of n levels (dB): how far an echo and the strongest echo at least m samples behind it both
// stand above the deepest dip between them.
void gap(int q, int n, int m, const float *P, float *O) {
  for (int i = 0; i < q; i++) {
    const float *p = P+(size_t)i*n; float *o = O+(size_t)i*n; int k = n-1; o[n-1] = 0;
    std::vector<int> late(n); for (int j = n-1; j >= 0; j--) { if (p[j] > p[k]) k = j; late[j] = k; }
    for (int j = 0; j < n-1; j++) {
      int e = late[j+1]; o[j] = 0; if (e-j < m) continue; float lo = p[j]; for (int s = j; s <= e; s++) lo = std::min(lo, p[s]);
      o[j] = std::min(p[j], p[e])-lo;
    }
  }
}
// 1 if scatterer i is in line of sight of point o over height map Z (ny,nx; cell g; origin x0,y0) and past a fish
// ellipsoid (centre fc, heading unit fh in xy, half axes fa; fa[0] <= 0 disables it).
void visible(int n, const double *s, const double *o, const float *Z, int ny, int nx, double g, double x0, double y0,
             const double *fc, const double *fh, const double *fa, unsigned char *vis) {
  for (int i = 0; i < n; i++) {
    double dx = s[3*i]-o[0], dy = s[3*i+1]-o[1], dz = s[3*i+2]-o[2], L = std::sqrt(dx*dx+dy*dy);
    int m = (int)(L/g); vis[i] = 1;
    for (int q = 1; q < m-1; q++) {
      double f = (double)q/m, x = o[0]+f*dx, y = o[1]+f*dy, z = o[2]+f*dz; int a = (int)((x-x0)/g), b = (int)((y-y0)/g);
      if (a < 0 || b < 0 || a >= nx || b >= ny) continue; if (Z[(size_t)b*nx+a] > z+0.01) { vis[i] = 0; break; }
    }
    if (vis[i] && fa[0] > 0) {
      auto loc = [&](double X, double Y, double Zz, double *l) { l[0] = (X*fh[0]+Y*fh[1])/fa[0]; l[1] = (-X*fh[1]+Y*fh[0])/fa[1]; l[2] = Zz/fa[2]; };
      double A[3], B[3]; loc(o[0]-fc[0], o[1]-fc[1], o[2]-fc[2], A); loc(dx, dy, dz, B);
      double a = B[0]*B[0]+B[1]*B[1]+B[2]*B[2], b = A[0]*B[0]+A[1]*B[1]+A[2]*B[2], c = A[0]*A[0]+A[1]*A[1]+A[2]*A[2]-1;
      double disc = b*b-a*c; if (disc > 0) { double t = (-b-std::sqrt(disc))/a; if (t > 0 && t < 0.999) vis[i] = 0; }
    }
  }
}
}
