import numpy as np,sys
from scipy.interpolate import PchipInterpolator
from PIL import Image,ImageFilter
from concurrent.futures import ThreadPoolExecutor
from collections import deque

r2=np.linspace(-1,1,1920,dtype='f')[None,:]**2+np.linspace(-.5625,.5625,1080,dtype='f')[:,None]**2
falloff=1-.064*r2**1.42
curve=PchipInterpolator([0,16,32,56,90,138,180,213,235,255],
                        [2,7.28,22,44,79.5,133,179,227,252,254])(np.arange(256)).astype('f')

def grade(frame,im):
 # A uniform optical response gently rolls off subpixel edges before sensor grain.
 rgb=np.asarray(im.filter(ImageFilter.GaussianBlur(.49)),dtype='f')
 r,g,b=rgb.transpose(2,0,1)
 luma=.2126*r+.7152*g+.0722*b
 y=Image.fromarray(luma.astype('B'))
 mid=np.asarray(y.filter(ImageFilter.GaussianBlur(13)))
 glow=Image.fromarray(np.uint8(np.maximum(luma-223,0)*7)).filter(ImageFilter.GaussianBlur(6))
 Y=curve[luma.round().astype('B')]
 Y+=(luma-mid)*.045
 Y=np.maximum(Y,2.45)*falloff
 Y+=np.asarray(glow)*.027
 Y+=np.random.default_rng(913+frame).standard_normal(Y.shape,dtype='f')*.94
 strength=1.108*np.minimum(1,(Y.clip(0)+6.3)/(luma+2.5))
 strength*=.86+.14*np.clip(Y/25,0,1)
 for c in [r,g,b]:
  c[:]=(c-luma)*strength+Y+.5
 return Image.fromarray(rgb.clip(0,255).astype('B'))

def process(i):return grade(i,Image.open('build/final/f%04d.png'%i)).tobytes()
if __name__=='__main__':
 with ThreadPoolExecutor(8) as pool:
  queue=deque()
  for i in range(577):
   queue.append(pool.submit(process,i))
   if len(queue)>12:sys.stdout.buffer.write(queue.popleft().result())
  for result in queue:sys.stdout.buffer.write(result.result())
