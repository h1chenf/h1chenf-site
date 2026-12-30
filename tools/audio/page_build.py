import json,glob,os
P='/tmp/sfx/page/'; M=dict(rain={},step={},hit={},body={},foe={},cue={},act={},bed={},film={},size={})
for f in glob.glob(P+'m_*.json'):
    for k,v in json.load(open(f)).items(): M[k].update(v)
for f in sorted(glob.glob(P+'audio/*.mp3')): M['size'][os.path.basename(f)[:-4]]=os.path.getsize(f)
s=open(P+'index.src.html').read().replace('/*MANIFEST*/',json.dumps(M,separators=(',',':'))); open(P+'index.html','w').write(s); print(len(s)//1024,'KB')
