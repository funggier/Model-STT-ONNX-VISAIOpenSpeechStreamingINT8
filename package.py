"""Build and verify typed data-only VISAI CTC streaming package from immutable public asset pins."""
import argparse, hashlib, json, tempfile, zipfile, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
META=json.loads((ROOT/'source.json').read_text('utf-8'))
PKG={'id':'visai-openspeech-streaming-int8','version':'1.0.0','kind':'stt','title':'VISAI OpenSpeech Streaming Flash (INT8, 400 ms)','languages':['th','en','zh']}
RUNTIME={'provider':'localonnx','adapter':'visai-openspeech-ctc-stream-v1','model':'assets/encoder_chunk_c5.int8.onnx','frontend':'assets/frontend.fp32.onnx','spec':'assets/spec.json','tokenizer':'assets/tokenizer.model'}
RIGHTS={'spdx':'CC-BY-SA-4.0','url':'https://creativecommons.org/licenses/by-sa/4.0/','attribution':'VISAI OpenSpeech by VISAI AI; INT8 conversion by PyThaiNLP. Repackaged unchanged with license and notice.','source':META['source'],'review_status':'verified','usage':'commercial-allowed'}
def sha(data):return hashlib.sha256(data).hexdigest()
def check(n,data):
 if n.startswith('assets/'):
  pin=META['assets'][n.split('/')[-1]]
  if len(data)!=pin['size'] or sha(data)!=pin['sha256']:raise ValueError('Pinned asset differs: '+n)
  if 'git_blob' in pin and hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=pin['git_blob']:raise ValueError('Source Git blob differs: '+n)
 else:
  if data!=(ROOT/n).read_bytes():raise ValueError('License or notice differs: '+n)
def verify(p):
 names={'assets/'+n for n in META['assets']}|{'LICENSE.txt','NOTICE.txt'}
 with zipfile.ZipFile(p) as z:
  entries=z.namelist()
  if len(entries)!=len(names)+1 or entries[0]!='manifest.json' or set(entries[1:])!=names:raise ValueError('Archive entries differ')
  m=json.loads(z.read('manifest.json'))
  if m['format']!='nori.model-package' or m['format_version']!=1 or m['package']!=PKG or m['runtime']!=RUNTIME or m['rights']!=RIGHTS or set(m['files'])!=names:raise ValueError('Manifest differs')
  for n in names:
   data=z.read(n);check(n,data)
   if m['files'][n]!={'sha256':sha(data),'size':len(data)}:raise ValueError('Payload digest differs '+n)
 return {'file':str(p),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'source_revision':META['source_revision'],'assets_verified':True,'inference_tested':False}
def build(a):
 out=a.output
 if out.exists() or out.suffix.lower()!='.onnxmodel':raise ValueError('Choose a new .onnxmodel path')
 paths={'assets/'+n:a.assets/n for n in META['assets']};paths.update({'LICENSE.txt':ROOT/'LICENSE.txt','NOTICE.txt':ROOT/'NOTICE.txt'})
 contents={}
 for n,p in paths.items():
  if not p.is_file() or p.is_symlink():raise ValueError('Missing/unsafe input '+str(p))
  data=p.read_bytes();check(n,data);contents[n]=data
 m={'format':'nori.model-package','format_version':1,'package':PKG,'runtime':RUNTIME,'rights':RIGHTS,'files':{n:{'sha256':sha(data),'size':len(data)} for n,data in sorted(contents.items())}}
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent,prefix='.visai-stream-') as d:
  zpath=Path(d)/out.name
  with zipfile.ZipFile(zpath,'x') as z:
   def write(n,data):
    i=zipfile.ZipInfo(n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,data,compresslevel=5)
   write('manifest.json',json.dumps(m,ensure_ascii=False,separators=(',',':')).encode())
   for n,data in sorted(contents.items()):write(n,data)
  verify(zpath)
  with zpath.open('rb') as src,out.open('xb') as dst:shutil.copyfileobj(src,dst)
 print(json.dumps(verify(out),ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True);b=sub.add_parser('build');b.add_argument('--assets',type=Path,required=True);b.add_argument('--output',type=Path,required=True);v=sub.add_parser('verify');v.add_argument('package',type=Path)
 a=p.parse_args();build(a) if a.command=='build' else print(json.dumps(verify(a.package),ensure_ascii=False))
