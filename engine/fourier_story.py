"""Time and geometry contract for EP050. Complex coordinates are in the drawing plane."""
import numpy as np

SHOTS=[
    (0,3,64,2,'圆规能画出一只水獭吗？','金色笔尖沿着青绿色的轮廓走'),
    (3,8,1,0,'一个向量只能画圆','圆的半径看振幅，转速看频率'),
    (8,14,5,1,'五个圆，接成一支笔','把轮廓采成 1024 个点，再算每个频率的系数'),
    (14,22,20,2,'二十个圆，转出轮廓','向量首尾相接，最后一点就是笔尖'),
    (22,37,64,2,'六十四个圆，画出更多细节','顺转与逆转的向量，共用一个周期'),
    (37,42,64,3,'几乎重合，不是完全相同','金线将抽样点处的偏差放大 32 倍'),
    (42,45,64,3,'一条轮廓，许多种转速','这里比较的是采样点的均方根误差')]
N=1024
DURATION=45
REVEAL=37
GAIN=32


def state(frame,fps):
    if fps not in (30,60) or not 0<=frame<DURATION*fps:
        raise ValueError('frame outside EP050 time grid')
    j=next(j for j,s in enumerate(SHOTS) if s[0]*fps<=frame<s[1]*fps)
    s=SHOTS[j]
    # Include the closed endpoint before each cut. Reveal moves over all sampling points.
    u=(frame-s[0]*fps)/((s[1]-s[0])*fps-1)
    return j,s,u


def chain_at(center,k,c,m,phase):
    return np.r_[center,center+np.cumsum(c[:m]*np.exp(2j*np.pi*k[:m]*phase))]


def growing_trace(curve,phase,tip):
    """A partial trail ends exactly at the moving pen, even between cached grid points."""
    index=int(np.floor(phase*(len(curve)-1)))
    return np.r_[curve[:index+1],tip]


def residual_vectors(original,model,stride=16):
    if len(original)!=len(model) or stride<=0: raise ValueError('incompatible samples')
    selected=np.arange(0,len(model),stride)
    return np.column_stack([model[selected],model[selected]+GAIN*(original[selected]-model[selected])])
