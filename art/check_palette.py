# every drawn pixel must be a palette colour, fully opaque or fully clear. run from the project root
import re,glob,sys,numpy as np; from PIL import Image
pal={int(h,16) for m in re.findall(r'colors="([^"]+)"',open('data/palette.xml').read()) for h in m.split()}; bad=[]; fs=sorted(glob.glob('web/assets/*.png'))
for f in fs:
    a=np.array(Image.open(f).convert('RGBA')).reshape(-1,4).astype(int); a=a[a[:,3]>0]; c=set(((a[:,0]<<16)|(a[:,1]<<8)|a[:,2]).tolist()); o=c-pal
    if o or set(np.unique(a[:,3]))-{255}: bad.append((f.split('/')[-1],len(o)))
print(len(fs),'art files,',len(bad),'off palette',bad[:8])
sys.exit(bool(bad))
