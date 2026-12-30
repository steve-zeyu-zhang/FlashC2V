#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
using namespace std;
constexpr int W=1920, H=1080, N=W*H;
using byte3=array<uint8_t,3>;
static byte3 rgb[N], image[N];
static float y[N], highlights[N], tmp[N], glow[N], local[N];
void blur(const float *src, float *dst,int r){
    const float k=1.f/(2*r+1);
    #pragma omp parallel for
    for(int j=0;j<N;j+=W){
        float a=src[j]*r;
        for(int i=0;i<=r;i++)a+=src[j+i];
        for(int i=0;i<W;i++){
            tmp[j+i]=a*k;
            a+=src[j+min(W-1,i+r+1)]-src[j+max(0,i-r)];
        }
    }
    #pragma omp parallel for
    for(int b=0;b<W;b+=64){
        float a[64]={};
        for(int j=-r;j<=r;j++)for(int i=0;i<64;i++)a[i]+=tmp[W*max(0,j)+b+i];
        for(int j=0;j<H;j++)for(int i=0;i<64;i++){
            dst[j*W+b+i]=a[i]*k;
            a[i]+=tmp[W*min(H-1,j+r+1)+b+i]-tmp[W*max(0,j-r)+b+i];
        }
    }
}
int main(){
    // AgX output in full-range sRGB. Adjust luminance and chroma separately.
    float lut[256], x[]={0,6,20,42,84,128,173,200,223,239,255};
    float v[]={0,5.0f,25.5f,53,92,131,177,213,246,250,253};
    for(int j=0;j<10;j++)for(int i=x[j];i<=x[j+1];i++)
        lut[i]=v[j]+(v[j+1]-v[j])*(i-x[j])/(x[j+1]-x[j]);
    for(unsigned f=0;;f++){
        size_t n=fread(rgb,1,sizeof(rgb),stdin);
        if(!n)return ferror(stdin);
        if(n!=sizeof(rgb))return 1;
        #pragma omp parallel for
        for(int i=0;i<N;i++){
            y[i]=.299f*rgb[i][0]+.587f*rgb[i][1]+.114f*rgb[i][2];
            highlights[i]=max(0.f,y[i]-208);
        }
        blur(highlights,glow,8);
        blur(glow,glow,13);
        blur(y,local,4);
        #pragma omp parallel for
        for(int j=0;j<H;j++){
            uint32_t rand=4755739u+f*306863u+j*48071u;
            auto grain=[&](){
                rand^=rand<<13;rand^=rand>>17;rand^=rand<<5;
                return float(rand>>8)*(1.f/16777216.f)-.5f;
            };
            for(int i=0;i<W;i++){
                int p=W*j+i;
                float u=(i-959.5f)/1101, w=(j-539.5f)/1101;
                float r2=u*u+w*w;
                float vignette=1.f-.077f*r2*r2;
                float L=y[p];
                int b=min(254,int(L));
                float target=lut[b]+(L-b)*(lut[b+1]-lut[b]);
                float small=4*L-y[j?p-W:p]-y[j+1<H?p+W:p]-y[i?p-1:p]-y[i+1<W?p+1:p];
                float detail=clamp((L-local[p])*.106f+small*.092f,-12.f,12.f);
                float luma=target+detail*.68f+.092f*glow[p];
                float noise=(grain()+grain()+grain())*2.46f;
                float sat=.788f*min(1.f,(258.f-target)/max(1.f,255-L));
                for(int k=0;k<3;k++){
                    float color=luma+sat*(rgb[p][k]-L);
                    float white=k==0?1.027f:k==1?.989f:.99f;
                    color*=1+(white-1)*clamp(2.3f-luma*.008f,0.f,1.f);
                    image[p][k]=uint8_t(clamp(color*vignette+noise+.5f,0.f,255.f));
                }
            }
        }
        if(fwrite(image,1,sizeof(image),stdout)!=sizeof(image))return 1;
    }
}
