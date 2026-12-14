from pathlib import Path
import shutil,sys,zipfile
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
def long(p):return '\\\\?\\'+str(p.resolve()) if sys.platform=='win32' else str(p)
for part in ['reports','test-results','outputs/androidTest-results','outputs/unit_test_code_coverage','outputs/code_coverage']:
 source=root/'app/build'/part
 if source.exists():shutil.copytree(long(source),long(out/part),dirs_exist_ok=True)
with zipfile.ZipFile(long(out/'original_reports.zip'),'w',zipfile.ZIP_DEFLATED) as z:
 for folder in ['reports','test-results','outputs/androidTest-results','outputs/unit_test_code_coverage','outputs/code_coverage']:
  source=root/'app/build'/folder
  if source.exists():
   for p in source.rglob('*'):
    if p.is_file():z.write(long(p),p.relative_to(root).as_posix())
print('Original reports archived; no credentials included.')
