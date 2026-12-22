"""Μικρές διορθώσεις ιστορικής ακρίβειας με κώδικα (πλάνα 12, 14, 20). Διαβάζει ep11/gen, γράφει ep11/fin."""
import cv2,numpy as np
G='/home/user/ep11/gen/';F='/home/user/ep11/fin/'
# 20: κράνος Brodie (δεν υπήρχε το 1914) -> μαλακό πηλήκιο, κεφάλι του διπλανού
im=cv2.imread(G+'20.png'); ox,oy=1250,1000
sx,sy,w,h=ox+120,oy+10,37,39; head=im[sy:sy+h,sx:sx+w].copy()
sky=np.median(im[oy+2:oy+12,ox+20:ox+60].reshape(-1,3),0)
hm=np.zeros(im.shape[:2],np.uint8); cv2.ellipse(hm,(ox+52,oy+46),(24,17),0,0,360,255,-1); hm=cv2.GaussianBlur(hm,(0,0),1.2).astype('float32')[...,None]/255
hm[oy+66:]=0
im=(im*(1-hm)+sky*hm)
hd=cv2.resize(head,None,fx=.98,fy=.98,interpolation=cv2.INTER_AREA).astype('float32'); hh,hw=hd.shape[:2]
px,py=ox+34,oy+29; hd=np.minimum(hd/sky,1)
im[py:py+hh,px:px+hw]*=hd
cv2.imwrite(F+'20.png',np.clip(im,0,255).astype('uint8'))
# 14: τουφέκια έξω (άοπλοι)
im=cv2.imread(G+'14.png'); o=(330,520); m=np.zeros(im.shape[:2],np.uint8)
for a,b,c,d in [(64,82,82,124),(58,196,79,262),(299,92,318,136),(296,206,319,288),(486,190,504,272)]:
    cv2.rectangle(m,(o[0]+int(a/1.5),o[1]+int(b/1.5)),(o[0]+int(c/1.5),o[1]+int(d/1.5)),255,-1)
cv2.imwrite(F+'14.png',cv2.inpaint(im,m,4,cv2.INPAINT_TELEA))
# 12: καπνός από το φουγάρο του κατεστραμμένου ζυθοποιείου έξω
im=cv2.imread(G+'12.png').astype('float32'); pap=np.percentile(im[:200,800:1500].reshape(-1,3),60,0)
a=np.zeros(im.shape[:2],np.float32); a[:136]=1; a[:330,385:800]=1; a=cv2.GaussianBlur(a,(0,0),5); a[:128]=1; a[150:,260:385]=0
g=im.mean(2); a[128:]*=np.clip((g[128:]-105)/30,0,1)
r=np.random.default_rng(3).normal(0,1.6,im.shape[:2]).astype('float32')[...,None]
im=im*(1-a[...,None])+(pap+r)*a[...,None]
cv2.imwrite(F+'12.png',np.clip(im,0,255).astype('uint8'))
# 14: επωμίδα στο παλτό του Στόκγουελ -> τρίχωμα από δίπλα (χρήστης 22/12: χωρίς επωμίδες)
im=cv2.imread(F+'14.png').astype('float32'); s=2.895; o=np.array([700,1130])
P=np.array([(318,398),(352,368),(480,372),(560,388),(606,450),(600,470),(528,512),(440,470),(335,432)])/s+o
m=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(m,[P.round().astype(np.int32)],255); m=cv2.GaussianBlur(cv2.dilate(m,np.ones((3,3),np.uint8)),(0,0),1.3).astype('float32')[...,None]/255
src=cv2.warpAffine(im,np.float32([[1,0,88],[0,1,-62]]),(im.shape[1],im.shape[0]))
cv2.imwrite(F+'14.png',np.clip(im*(1-m)+src*m,0,255).astype('uint8'))
# 18 (από το d78c967b…, ανοιχτό παλτό): επωμίδα -> τρίχωμα
im=cv2.imread(G+'18b.png').astype('float32'); o=np.array([200,1620])
P=np.array([(58,176),(74,92),(130,88),(222,146),(300,196),(415,248),(512,322),(574,404),(566,428),(486,476),(438,474),(325,372),(200,282),(100,226)])+o
m=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(m,[P.astype(np.int32)],255); m=cv2.GaussianBlur(m,(0,0),2.2).astype('float32')[...,None]/255
src=cv2.warpAffine(im,np.float32([[1,0,125],[0,1,-215]]),(im.shape[1],im.shape[0]))
cv2.imwrite(F+'18.png',np.clip(im*(1-m)+src*m,0,255).astype('uint8'))
# 41: μουστάκι έξω (ο φον Ζίνερ είναι ξυρισμένος)
im=cv2.imread(G+'41.png').astype('float32'); x,y=735,1310; face=im[y+28,x+28].copy()
im[y+25:y+32,x+29:x+36]=face; im[y+24:y+31,x+36:x+39]*=.9; im[y+31,x+31:x+35]=face*.72
im[y+24:y+33,x+28:x+37]=cv2.GaussianBlur(im[y+22:y+35,x+26:x+39],(0,0),.7)[2:11,2:11]
cv2.imwrite(F+'41.png',np.clip(im,0,255).astype('uint8'))
# 37: η ζωγραφισμένη λάμψη έξω (οι τρεις λάμψεις μπαίνουν στο render, πάνω στις λέξεις)
im=cv2.imread(G+'37.png').astype('float32'); x,y=340,30; pap=np.median(im[y+20:y+300,x+210:x+295].reshape(-1,3),0)
m=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(m,[np.array([(20,15),(205,15),(205,300),(150,309),(122,313),(20,320)])+[x,y]],255); m=cv2.GaussianBlur(m,(0,0),1.5).astype('float32')[...,None]/255
g=cv2.GaussianBlur(np.random.default_rng(7).normal(0,2.2,im.shape[:2]).astype('float32'),(0,0),.8)[...,None]
cv2.imwrite(F+'37.png',np.clip(im*(1-m)+(pap+g)*m,0,255).astype('uint8'))
