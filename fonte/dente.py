"""Simbolo do dente (redesenhado a partir da logo original): contorno + traco interno, em curvas suaves."""
from PIL import Image,ImageDraw
import numpy as np
O=[(165,30),(110,17),(60,10),(30,18),(14,50),(10,100),(20,160),(40,215),(60,270),(78,330),(95,366),(110,352),(124,300),(142,256),(168,240),(193,252),(210,292),(226,342),(246,366),(262,352),(276,300),(290,248),(306,194),(322,138),(331,80),(326,36),(305,14),(262,11),(214,19)]
SW=[(176,42),(200,43),(225,37),(248,26),(268,16)]
def cr(P,closed,n=40):
    P=np.array(P,float);out=[]
    m=len(P);rng=range(m) if closed else range(m-1)
    for i in rng:
        p0=P[(i-1)%m] if closed or i>0 else P[0];p1=P[i];p2=P[(i+1)%m];p3=P[(i+2)%m] if closed or i+2<m else P[-1]
        for t in np.linspace(0,1,n,endpoint=False):
            t2,t3=t*t,t*t*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    if not closed:out.append(P[-1])
    return np.array(out)
def mask(scale=4,w=9.5,pad=12):
    W,H=int((340+2*pad)*scale),int((380+2*pad)*scale);im=Image.new('L',(W,H),0);d=ImageDraw.Draw(im)
    for pts,closed,taper in((O,True,False),(SW,False,True)):
        c=cr(pts,closed)
        for k,(x,y) in enumerate(c):
            ww=w*(0.25+0.75*k/len(c)) if taper else w
            r=ww*scale/2;X,Y=(x+pad)*scale,(y+pad)*scale;d.ellipse((X-r,Y-r,X+r,Y+r),fill=255)
    return im
