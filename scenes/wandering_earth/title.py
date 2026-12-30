from PIL import Image,ImageDraw,ImageFont
from random import Random
import math
# Individual brush trajectories for the eight characters of the station name
letters=[
'23,7 19,22 10,39 2,48/22,13 37,28/17,33 23,40/9,51 36,43 23,68/12,63 29,80/40,13 92,7/68,12 57,29/44,33 45,68/44,33 83,26 81,66/64,41 61,69 51,81 30,94/65,74 77,80 93,93',
'29,5 19,23/10,23 10,60 3,89/11,26 40,20 39,84 34,93 24,83/3,53 45,41/20,32 27,41/19,61 28,72/59,5 70,18/45,33 93,23/58,48 55,73 42,93/57,47 77,42 74,76 78,87 94,87 95,68',
'24,11 29,35/27,13 78,7 71,30/29,34 71,29/16,45 16,79/17,46 83,39 81,78/49,53 47,67 35,82 9,94/53,73 71,80 90,94',
'9,11 10,53 8,93/10,13 88,7 90,81 86,94 75,86/12,88 83,82/24,30 73,23/48,28 47,69/28,51 70,44/20,74 79,65/61,51 70,59',
'9,10 9,94/10,13 37,7 21,35 32,48 31,62 25,69 15,64/48,16 83,10/37,39 93,30/65,36 64,85 60,94 49,84/46,50 38,67 28,77/77,50 93,71',
'39,4 51,14/13,19 7,38/14,23 92,16 83,32/39,30 29,42 10,53/56,30 72,37 84,47/23,56 75,49/50,56 48,84/6,90 95,81',
'14,7 25,19/7,27 7,91/33,14 89,8 90,83 86,94 71,87/29,33 30,76/29,34 69,27 68,70/31,54 67,48/31,74 68,69',
'18,10 26,24/4,37 42,29/12,47 22,68/35,42 28,77/1,84 44,70/62,6 60,53/62,30 94,24/45,56 48,92/46,57 90,49 85,86/48,90 87,85']
rng=Random(11)
im=Image.new('L',(2560,400));draw=ImageDraw.Draw(im)
for j,paths in enumerate(letters):
 for line in paths.split('/'):
  ps=[tuple(map(int,p.split(','))) for p in line.split()]
  for k,(a,b) in enumerate(zip(ps,ps[1:])):
   bend=rng.uniform(-1.8,1.8)
   for i in range(45):
    u=i/44;v=(k+u)/(len(ps)-1)
    x,y=[a[l]*(1-u)+b[l]*u+bend*math.sin(math.pi*u) for l in range(2)]
    w=1.25+2.1*math.sin(math.pi*(v**.68))+.42*math.cos(8*u)+rng.uniform(-.32,.32)
    X=4*(j*56.4+.531*(x+(50-y)*.089)+4);Y=4*(y*.586+1)
    draw.ellipse((X-1.65*w,Y-2.33*w,X+1.65*w,Y+2.33*w),255)
text='THE NAVIGATION PLATFORM INTERNATIONAL SPACE STATION'
ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',148)
eng=Image.new('L',(math.ceil(ft.getlength(text))+16,180))
ImageDraw.Draw(eng).text((4,0),text,font=ft,fill=255,stroke_width=3)
im.paste(eng.crop(eng.getbbox()).resize((2496,108),Image.Resampling.LANCZOS),(14,264))
open('build/letters','wb').write(im.resize((640,100),Image.Resampling.LANCZOS).tobytes())
