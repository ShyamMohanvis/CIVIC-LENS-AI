import numpy as np
def decide(s,cfg):
 s=s-np.array(cfg['offset'])
 pred=s.argmax(1)
 gaps=np.sort(s,axis=1)[:,-1]-np.sort(s,axis=1)[:,-2]
 rejected=(s.max(1)<cfg['floor'])|(gaps<cfg['margin'])
 pred[(pred!=6)&rejected]=7
 return pred,gaps
