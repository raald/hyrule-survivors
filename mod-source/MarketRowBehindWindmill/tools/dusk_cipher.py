"""Perforated blackened brass plate with two rings of reading windows."""
import math
import random

MODEL = 'DuskIsland_CipherPlate'
ATLAS = 'DuskIsland_Old_Cipher_Black_Brass_Alb'


def paint():
    rng = random.Random(217)
    def pixel(i,j):
        x,y = i-235,j-255
        r = math.hypot(x,y)
        angle = math.atan2(y,x)
        patina = 4*math.sin(1.7*r)+rng.uniform(-5,5)
        dial = abs(r-206)<2 or abs(r-126)<2 or abs(r-47)<3
        mark = 189<r<202 and math.cos(angle*60)>.75
        star = r < 43 and min(abs(x),abs(y))+.19*max(abs(x),abs(y)) < 8
        if i>480 or dial or mark or star:
            v = 26*math.sin(.013*i+.026*j)+patina
            return round(199+v), round(147+v), round(63+v)
        v = round(patina + 3*math.sin(.081*x-.03*y))
        return 17+v,16+v,23+v
    return [[pixel(i,j) for i in range(512)] for j in range(512)]


def plate():
    from skiff_model import Mesh, mix
    mesh = Mesh()
    # Each hole goes through both faces. Keep the outlines at every LOD.
    def point(r,i):
        a = i*math.tau/8
        return (r*math.cos(a),r*math.sin(a))
    def face(corners):
        for sign in (-1,1):
            mesh.quad(*[(x,y,sign*.012) for x,y in corners], None, flip=sign<0,
                      uv=[(235+1120*x,255-1120*y) for x,y in corners])
    def edge(p,q,detail=0):
        mesh.quad((*p,-.012), (*q,-.012), (*q,.012), (*p,.012), None, detail,
                  uv=((486,16),(506,16),(506,442),(486,442)))
    for i in range(8):
        # The hub has a stamped star. The outer lip is rounder than the
        # inner dial, with a second segment between each pair of ticks.
        face([(0.,0.),point(.049,i),point(.049,i+.5),point(.049,i+1)])
        for k,(a,b) in enumerate(((.049,.119),(.119,.188))):
            rim = [point(a,i),point(b,i),point(b,i+1),point(a,i+1)]
            center = point((a+b)*.48,i+.5+(.105 if (k+i)%2 else -.105))
            hole = [mix(center,p,.34 if k==0 else .25) for p in rim]
            for j in range(4):
                face((rim[j-1],rim[j],hole[j],hole[j-1]))
                edge(hole[j],hole[j-1],1)
        for t in (i,i+.5):
            p,q = point(.2,t),point(.2,t+.5)
            face([mix(point(.188,i),point(.188,i+1),t-i),p,q,
                  mix(point(.188,i),point(.188,i+1),t-i+.5)])
            edge(p,q)
    return mesh
