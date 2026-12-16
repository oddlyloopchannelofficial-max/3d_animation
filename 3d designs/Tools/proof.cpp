#include <algorithm>
#include <cmath>
using namespace std;
extern "C" void draw(int w,int h,unsigned char* pixels,float* depth,float* v,int* tri,int n,unsigned char* tex,int tw,int th){
 for(int i=0;i<n;i++,tri+=3){
 float *a=v+6*tri[0],*b=v+6*tri[1],*c=v+6*tri[2];
 float dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1],d=dx*ey-dy*ex;
 if(fabs(d)<1e-7)continue;
 int x0=max(0,(int)min({a[0],b[0],c[0]})),x1=min(w-1,(int)max({a[0],b[0],c[0]}));
 int y0=max(0,(int)min({a[1],b[1],c[1]})),y1=min(h-1,(int)max({a[1],b[1],c[1]}));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
 float u=((x-a[0])*ey-(y-a[1])*ex)/d,t=((y-a[1])*dx-(x-a[0])*dy)/d,s=1-u-t;
 if(min({s,u,t})<0)continue;
 int p=y*w+x;float z=s*a[2]+u*b[2]+t*c[2];if(z<=depth[p])continue;depth[p]=z;
 int X=(int)floor((s*a[3]+u*b[3]+t*c[3])*tw),Y=(int)floor((s*a[4]+u*b[4]+t*c[4])*th);
 auto col=tex+3*(((Y%th+th)%th)*tw+(X%tw+tw)%tw);float k=s*a[5]+u*b[5]+t*c[5];
 for(int j=0;j<3;j++)pixels[3*p+j]=min(255.f,k*col[j]);
 }}}
