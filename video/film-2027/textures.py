"""Bois, bande tissée, papier vierge et carton de vœux : tout ce qui n'est pas un document existant."""
import numpy as np, cv2, os
D=os.path.dirname(os.path.abspath(__file__))+"/tex/"; r=np.random.default_rng(7)
def bruit(h,w,fy,fx,o=5):
    s=np.zeros((h,w),'f4'); a=1
    for k in range(o):
        g=r.normal(size=(max(4,int(fy*2**k)),max(4,int(fx*2**k)))).astype('f4'); s+=a*cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC); a*=.55
    return (s-s.mean())/s.std()
H,W=3400,6000; img=np.zeros((H,W,3),'f4'); y0=0; haut=np.zeros((H,W),'f4')
for i,h in enumerate([610,720,560,690,820]):           # lames d'iroko
    h=min(h,H-y0); yy=np.linspace(0,1,h)[:,None]
    v=bruit(h,W,3,3,3)*.10+yy*(6+2*r.random())+bruit(h,W,2,2,2)*.25
    cernes=.5+.5*np.sin(v*9+bruit(h,W,8,3,3)*.5)
    fil=bruit(h,W,260,14,3); pores=np.clip(bruit(h,W,h/3,60,2)-1.5,0,2)
    t=np.clip(.46+.17*(cernes-.5)+.07*fil+.05*bruit(h,W,2,4,3)+r.normal()*.03,0,1)-pores*.10
    a,b=np.array([.055,.105,.20]),np.array([.20,.36,.56])      # BGR
    img[y0:y0+h]=a+(b-a)*np.clip(t,0,1)[...,None]; haut[y0:y0+h]=.5+.10*fil-.25*pores
    img[y0:y0+5]*=.25; haut[y0:y0+6]=0; y0+=h
cv2.imwrite(D+"bois.png",np.clip(img*255,0,255).astype('u1')); cv2.imwrite(D+"bois_h.png",np.clip(haut*255,0,255).astype('u1'))
# bande tissée : indigo, écru, ocre, en blocs trame/chaîne comme les pagnes tissés de la région
u,n=12,150; B=[(66,38,24),(196,216,226),(40,122,196),(60,82,24)]; L=np.zeros((n*3,n,3),'f4')
for j in range(n*3):
    for i in range(n):
        lis=i%30; blo=(j//18)%6
        c=B[0] if not(12<=lis<15) else B[1]
        if blo==2 and lis<12: c=B[2]
        if blo==4 and lis>=15: c=B[1] if (j//3)%2 else B[0]
        if blo==5 and (j%18)in(8,9): c=B[3]
        L[j,i]=np.array(c)*(1.0 if (i+j)%2 else .80)
T=cv2.resize(L,(n*u,n*3*u),interpolation=cv2.INTER_NEAREST); x=np.arange(n*u)%u; yv=np.arange(n*3*u)%u
f=np.sin(np.pi*(x+.5)/u)[None]*np.sin(np.pi*(yv+.5)/u)[:,None]; cv2.imwrite(D+"tissu.png",np.clip(T*(.55+.5*f[...,None]),0,255).astype('u1')); cv2.imwrite(D+"tissu_h.png",(f*255).astype('u1'))
cv2.imwrite(D+"blanc.png",np.full((64,64,3),250,'u1'))
