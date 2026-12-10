"""Install only a fully validated native Cambridge rebuild, with rollback data."""
from cleanup_pipeline import *
from datetime import datetime,timezone

def atomic(p,b):
    tmp=p.with_name(p.name+'.cambridge.tmp');tmp.write_bytes(b);os.replace(tmp,p)

def main():
    assert not (HERE/'installation.json').exists(),'Already installed'
    build=json.loads((HERE/'build_manifest.json').read_text());stage=json.loads((BUILD/'stage.json').read_text())
    assert build['material_validation']['all_variants_verified'] and len(build['removed_references'])==112 and len(build['cells'])==81
    assert sha(PACKAGE/NAME)==build['plugin_sha256']
    assert all(sha(PACKAGE/rel)==meta['sha256'] for rel,meta in build['assets'].items())
    assert all(sha(Path(stage['paths'][n]))==expected for n,expected in build['source_hashes'].items()),'Source plugins changed during the rebuild'
    for version in ['v0.1.1','v0.2.0','v0.3.0']:
        manifest=ROOT/'Development/Performance'/version/'build_manifest.json'
        if manifest.exists():assert not set(json.loads(manifest.read_text()).get('assets',{}))&set(build['assets']),'Asset overlap with accepted repair '+version
    profile=ROOT/'profiles/FO4ME';before={p:p.read_bytes() for p in [profile/n for n in ['modlist.txt','plugins.txt','loadorder.txt']]};after={}
    for p,b in before.items():
        assert NAME.encode() not in b and MOD.encode() not in b
        nl=b'\r\n' if b'\r\n' in b else b'\n'
        if p.name=='modlist.txt':
            lines=b.splitlines(keepends=True);after[p]=lines[0]+b'+'+MOD.encode()+nl+b''.join(lines[1:])
        else:after[p]=b.rstrip(b'\r\n')+nl+(b'*' if p.name=='plugins.txt' else b'')+NAME.encode()+nl
    protected=list(profile.glob('*.ini'))+[ROOT/'overwrite/Perdition Sector World.esp']+list((ROOT/'__MO_Saves').rglob('*.fos'))
    hashes={str(p):sha(p) for p in protected};stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ');backup=HERE/'Backups'/stamp;backup.mkdir(parents=True)
    for p,b in before.items():(backup/p.name).write_bytes(b)
    dest=ROOT/'mods'/MOD;assert not dest.exists() and dest.resolve().is_relative_to((ROOT/'mods').resolve())
    try:
        shutil.copytree(PACKAGE,dest)
        for p,b in after.items():assert p.read_bytes()==before[p];atomic(p,b)
        assert all(sha(p)==h for p,h in hashes.items())
        assert all(sha(dest/rel)==meta['sha256'] for rel,meta in build['assets'].items())
    except BaseException:
        for p,b in before.items():atomic(p,b)
        if dest.exists():shutil.move(str(dest),str(backup/'IncompleteCandidate'))
        raise
    receipt={'installed_utc':stamp,'mod':MOD,'plugin':NAME,'backup':str(backup),'runtime_tested':False,'protected':hashes,'removed':112,'rebuilt_cells':81,'kb47_dynamic_bases_preserved':True,'static_vehicle_policy':build['static_vehicle_policy'],'published':False}
    (HERE/'installation.json').write_text(json.dumps(receipt,indent=2));print('Installed Cambridge cleanup: 112 removals, 81 rebuilt cells. In-game visual test pending.')

if __name__=='__main__':main()
