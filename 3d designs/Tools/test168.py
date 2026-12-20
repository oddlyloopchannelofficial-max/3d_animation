import json,subprocess,sys,unittest
from pathlib import Path
from runtime168 import checked
class Tests(unittest.TestCase):
 def setUp(self):
  self.a=json.loads(Path('asset_index.json').read_text());self.b=json.loads(Path('asset_manifest.json').read_text())
 def test_valid(self):self.assertEqual(len(checked(self.a,self.b)[0]),750)
 def test_duplicate(self):
  self.a[1]['id']=self.a[0]['id']
  with self.assertRaises(ValueError):checked(self.a,self.b)
 def test_hash(self):
  self.b[0]['sha256']='0'*64
  with self.assertRaises(ValueError):checked(self.a,self.b)
 def test_path(self):
  self.a[0]['path']=self.b[0]['uri']='../lost.glb'
  with self.assertRaises(ValueError):checked(self.a,self.b)
 def test_clip(self):
  self.b[0]['clips']=['Absent']
  with self.assertRaises(ValueError):checked(self.a,self.b)
 def test_dog(self):
  for clip,valid in [('Walk',True),('Flight',False)]:
   z=subprocess.run([sys.executable,str(Path(__file__).with_name('runtime168.py')),'--review','ANM_007_Dog','--clip',clip],capture_output=True)
   self.assertEqual(z.returncode==0,valid)
   if valid:self.assertEqual(json.loads(z.stdout)['mode'],'review_only')
   else:self.assertIn(b'Unknown clip',z.stderr)
if __name__=='__main__':unittest.main()
