"""Run the staged native editor in the user's normal signed-in desktop session."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,shutil,subprocess,sys,traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BUILD=Path(r'C:\workspace\perdition-shoreline-build-20261204')
STATE=HERE/'run_state.json'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mark(step,**extra):
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    state.update(step=step,updated_utc=datetime.now(timezone.utc).isoformat(),**extra)
    temp=STATE.with_suffix('.tmp');temp.write_text(json.dumps(state,indent=2));os.replace(temp,STATE)

def python(script,*args):
    subprocess.run([sys.executable,str(HERE/script),*args],cwd=HERE,check=True)

def native(argument,expected):
    assert shutil.disk_usage(BUILD).free>1024**3,'At least 1 GiB free space is required for this staged build'
    log=BUILD/'CKBuild.log'
    if log.exists():
        previous=BUILD/('before-'+argument.split(':')[0].lstrip('-')+'.log')
        shutil.copy2(log,previous);log.write_bytes(b'')
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    print('Running native editor:',argument,flush=True)
    process=subprocess.Popen([str(BUILD/'CreationKit.exe'),argument,'filtered','all'],cwd=BUILD,startupinfo=startup)
    mark('native-running',native_argument=argument,native_pid=process.pid)
    result=process.wait()
    mark('native-exited',native_argument=argument,native_exit_code=result,native_pid=None)
    if result==53:
        raise RuntimeError('Creation Kit could not initialize in this session (exit 53). Run this launcher from the signed-in Windows desktop with Steam open; do not run it as administrator.')
    assert result==0,('Native editor failed',result)
    assert (BUILD/'Data'/expected).is_file(),'Native output missing: '+expected
    return sha(BUILD/'Data'/expected)

def prune_copied_archives():
    # Remove only verified copies in this isolated build; never touch providers.
    sys.path.insert(1,str(HERE.parent/'v0.1.0'))
    from audit_build import inventory
    providers={}
    for _,folder in inventory()[0]+[('game',Path(r'C:\_Fallout 4\Data'))]:
        for p in folder.glob('*.ba2'):providers.setdefault(p.name.lower(),p)
    data=(BUILD/'Data').resolve();assert data.is_relative_to(Path(r'C:\workspace').resolve())
    rows=[];freed=0
    for p in data.glob('*.ba2'):
        assert p.resolve().parent==data
        source=providers[p.name.lower()];digest=sha(p)
        assert sha(source)==digest,'Copied input differs from original: '+p.name
        size=p.stat().st_size
        rows.append({'name':p.name,'source':str(source),'bytes':size,'sha256':digest})
        p.unlink();freed+=size
    (HERE/'pruned_archive_inputs.json').write_text(json.dumps({'copies_removed':rows,'bytes_recovered':freed,'originals_retained':True},indent=2))
    print('Recovered space from verified archive copies:',round(freed/1024**3,2),'GiB; original archives retained.',flush=True)

def preflight():
    stage=json.loads((BUILD/'stage.json').read_text())
    assert stage['removed']==['fallout4.esm:0B4568'] and len(stage['targets'])==9
    assert sha(BUILD/'source-seed.esp')==stage['seed_sha256']
    assert all(sha(stage['paths'][name])==digest and sha(BUILD/'Data'/name)==digest for name,digest in stage['source_hashes'].items()),'Staged/source plugin mismatch'
    assert sha(BUILD/'CreationKit.exe')==sha(Path(r'C:\workspace\perdition-cambridge-build-20261204\CreationKit.exe'))
    checks=json.loads((HERE/'shelter_validation.json').read_text());assert checks['passed'] and checks['tests']==6
    for rel,digest in checks['script_files'].items():
        assert sha(HERE/'package/Perdition Preservation Shelter Removal - Test'/rel)==digest
    sys.path.insert(1,str(HERE.parent/'v0.1.0'))
    from plugin_io import read_raw
    refs=[r for r in read_raw(BUILD/'runtime-seed.esp',{'REFR'}) if r['sig']=='REFR']
    assert len(refs)==1 and refs[0]['key']=='fallout4.esm:0B4568' and refs[0]['flags']&0x800
    report={'preflight_passed':True,'bus_refs':1,'cells':9,'material_variant_refs':len(stage['material_variants']),
            'shelter_script_checks':checks['tests'],'staged_plugins_verified':len(stage['source_hashes']),
            'native_build_required':True,'runtime_changes_installed':False}
    (HERE/'preflight.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)

def main(check_only=False):
    print('Perdition shoreline/shelter cleanup build. Keep Steam open; close Fallout 4 and Mod Organizer.',flush=True)
    if check_only:
        preflight();return
    if (HERE/'installation.json').exists():
        if not (HERE/'pruned_archive_inputs.json').exists():prune_copied_archives()
        mark('complete',runtime_tested=False)
        print('This update is already installed. See installation.json.');return
    from install_followup import process_check
    process_check()
    stage=json.loads((BUILD/'stage.json').read_text())
    assert all(sha(stage['paths'][name])==digest for name,digest in stage['source_hashes'].items()),'Source plugins changed since staging'
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    if not (BUILD/'precombine-validation.json').exists() or not state.get('geometry_sha256'):
        output=BUILD/'Data/CombinedObjects.esp'
        if not state.get('precombine_native_sha256'):
            digest=native('-GeneratePrecombined:PSShorelineCleanup.esp','CombinedObjects.esp')
            mark('precombined-native-complete',precombine_native_sha256=digest)
        else:assert sha(output)==state['precombine_native_sha256']
        # Restore only this build's working seed if a merge was interrupted.
        assert sha(BUILD/'source-seed.esp')==stage['seed_sha256']
        shutil.copy2(BUILD/'source-seed.esp',BUILD/'Data/PSShorelineCleanup.esp')
        python('cleanup_pipeline.py','materials')
        python('cleanup_pipeline.py','merge')
        mark('precombined-validated',geometry_sha256=sha(BUILD/'Data/PSShorelineCleanup.esp'))
    state=json.loads(STATE.read_text())
    assert sha(BUILD/'Data/PSShorelineCleanup.esp')==state['geometry_sha256']
    if not state.get('previs_native_sha256'):
        digest=native('-GeneratePreVisData:PSShorelineVisBuild.esp','PreVis.esp')
        mark('previs-native-complete',previs_native_sha256=digest)
    else:assert sha(BUILD/'Data/PreVis.esp')==state['previs_native_sha256']
    python('cleanup_pipeline.py','finish')
    python('verify_shelters.py')
    python('install_followup.py','--check-only')
    python('install_followup.py')
    mark('installed',runtime_tested=False)
    prune_copied_archives()
    mark('complete',runtime_tested=False)
    print('COMPLETE: update installed. Open Mod Organizer and test the riverfront bus and preservation shelters.',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--preflight',action='store_true')
    try:main(parser.parse_args().preflight)
    except BaseException as error:
        if isinstance(error,(KeyboardInterrupt,SystemExit)):raise
        mark('failed',error=str(error));traceback.print_exc();raise SystemExit(1)
