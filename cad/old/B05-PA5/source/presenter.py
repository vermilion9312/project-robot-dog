from build import *
def groupMatrices(q):
    return {group(k,n):dict(zip(('x','y','z','origin'),transform(k,a).T.tolist())) for k in stations for n,a in fk(q[k]).items()}
if __name__=='__main__':
    frames=read('evidence/gait.json')['walk']
    m=assembly()
    result=dict(bodies=list(m.meta.values()), neutral=groupMatrices({k:[0,0,0] for k in stations}), samples=[groupMatrices(f['q']) for f in frames],angles=[f['q'] for f in frames], drive=[{k:driver(q[0]) for k,q in f['q'].items()} for f in frames], shifts=[f['shift'] for f in frames],contacts=[f['contacts'] for f in frames],seconds=8)
    dump('model.json',result)
    print('groups',len(result['neutral']),'bodies',len(m.meta))
