"""Build offline credits from primary author pages and included mod metadata."""
from pathlib import Path
from collections import defaultdict
import html, json, re, sys

ROOT=Path(r'C:\Perdition Sector');HERE=Path(__file__).resolve().parent
SETUP=ROOT/'Development/Installer/v0.2.6-beta.1'

def clean(s):
    s=re.sub(r'\\x([0-9a-fA-F]{2,4})',lambda m:chr(int(m[1],16)),s)
    s=html.unescape(s).replace('\\n',' ').replace('\\"','"')
    s=re.sub(r'<[^>]*>|\[/?[^\]]+\]','',s)
    return ' '.join(s.replace('\ufeff','').split()).strip('" ')

def main():
    rows=json.loads((HERE/'credits_inventory_private.json').read_text())
    facts=json.loads((HERE/'credits_web_facts.json').read_text())
    by_id=defaultdict(set);by_plugin=defaultdict(set)
    for row in rows:
        for a in row['plugin_header_authors']:
            name=clean(a['name']);name=re.split(r'https?://',name)[0].strip(' :')
            if name:
                by_plugin[a['plugin'].lower()].add(name)
                if row['nexus_id']>0:by_id[str(row['nexus_id'])].add(name)
    output=[]
    for row in sorted(rows,key=lambda r:r['folder'].casefold()):
        name=row['folder'];mid=str(row['nexus_id']);fact=facts.get(mid)
        authors=[];provenance=[]
        if fact:
            author=clean(fact['author'])
            assert author and not author.startswith(('*','#'))
            authors.append(author);provenance.append({'type':'original author page','url':fact['url']})
        headers=[]
        for a in row['plugin_header_authors']:
            value=re.split(r'https?://',clean(a['name']))[0].strip(' :')
            if value and value not in headers:headers.append(value)
            if value:provenance.append({'type':'included plugin header','file':a['plugin'],'name':value})
        if not headers and row['nexus_id']>0:
            headers=sorted(by_id[mid])
            if headers:provenance.append({'type':'included sibling plugin metadata for the same Nexus mod','nexus_id':row['nexus_id']})
        if not headers:
            for p in (ROOT/'mods'/name).glob('*.ba2'):
                stem=re.split(r' - ',p.stem)[0].strip().lower()+'.esp'
                for value in sorted(by_plugin.get(stem,set())):
                    if value not in headers:headers.append(value);provenance.append({'type':'bundled counterpart plugin header','file':stem,'name':value})
        linked=[]
        for url, label in re.findall(r'\[url=(https?://[^\]]*(?:/users/|/profile/)[^\]]*)\]([^\[]+)\[/url\]',row['description'],re.I):
            label=clean(label);url=html.unescape(url).replace('http://','https://',1)
            if not 2<=len(label)<=80 or label.lower() in {'mods','my other mods','my mods','profile','here','homepage','nexus'}:continue
            if not any(a['url']==url for a in linked):linked.append({'name':label,'url':url})
        local=''
        if name.startswith('Perdition ') or name in {'Perdition_Intro','Perdition Menu'} or 'Faust' in name:
            local='Faust (Perdition Sector integration and local edits)'
            if 'Jug' in name:local+='; Jug / Jugulator (local collaboration)'
        if name=='Cleaned Masters':authors=['Bethesda Game Studios'];provenance.append({'type':'Fallout 4 and DLC game masters'})
        if name=='F4SE':
            authors=['Ian Patterson (ianpatt)','Stephen Abel (behippo)','Brendan Borthwick (plb)','F4SE contributors']
            row['url']='https://f4se.silverlock.org/'
            provenance.append({'type':'included original f4se_readme.txt','file':'f4se_0_06_23/f4se_readme.txt'})
        if name=='Side Aim Framework':
            authors=['Xi Fei Li (original Side Aim Framework)'];provenance.append({'type':'original framework attribution in supporting mod author notes','url':'https://www.nexusmods.com/fallout4/mods/65538'})
        output.append({'mod':name,'profile_state':'Enabled' if row['enabled'] else 'Optional / disabled',
                       'authors':authors,'included_header_credits':headers,'linked_contributors':linked,
                       'perdition_integration':local,'source_url':row['url'],
                       'nexus_mod_id':row['nexus_id'] if row['nexus_id']>0 else None,
                       'provenance':provenance,
                       'attribution_status':'Identified' if authors or headers else ('Local integration identified; original asset credits unresolved' if local else 'Original author not yet verified')})
    extras=[
        {'mod':'Fallout 4 and Creation Kit','authors':['Bethesda Game Studios'],'url':'https://fallout.bethesda.net/'},
        {'mod':'Mod Organizer 2','authors':['Tannin','LePresidente','Mod Organizer 2 development team and contributors'],'url':'https://github.com/ModOrganizer2/modorganizer'},
        {'mod':'7-Zip','authors':['Igor Pavlov and contributors'],'url':'https://www.7-zip.org/'},
        {'mod':'DepotDownloader','authors':['SteamRE contributors'],'url':'https://github.com/SteamRE/DepotDownloader'},
        {'mod':'xEdit / FO4Edit','authors':['ElminsterAU and the xEdit team'],'url':'https://github.com/TES5Edit/TES5Edit'},
    ]
    data={'title':'Perdition Sector - Credits','generated_for':'Installer 0.2.6-beta.1',
          'project_credits':['Faust - Perdition Sector concept, gameplay, campaign, integration and custom changes','Jug / Jugulator - project collaboration and local mod revisions'],
          'entries':output,'tools_and_platform':extras,
          'notes':['Thank you to the original creators, contributors, maintainers and patch authors whose work makes Perdition Sector possible.',
                   'Original mod-page creator credits, included plugin-header credits and local Perdition edits are identified separately. Inherited plugin headers may retain an upstream author.',
                   'Source links come from the installed Mod Organizer metadata. A few local variants or renamed folders may retain an upstream page; unresolved attribution is labeled explicitly.',
                   'Linked contributors are credited as linked by the original mod description; they are not automatically treated as the primary author.',
                   'Optional or disabled modlist entries are included and labeled. Original works remain the work of their respective creators.']}
    lines=['PERDITION SECTOR - CREDITS','Installer 0.2.6-beta.1','']+data['project_credits']+['']+data['notes']+['','TOOLS AND PLATFORM','']
    for e in extras:lines += [e['mod'],'  Credits: '+', '.join(e['authors']),'  '+e['url'],'']
    lines+=['MODLIST CREDITS - '+str(len(output))+' ENTRIES','']
    for i,e in enumerate(output,1):
        lines += [str(i)+'. '+e['mod']+' ['+e['profile_state']+']']
        if e['authors']:lines+=['  Original creator credit: '+'; '.join(e['authors'])]
        if e['included_header_credits']:lines+=['  Included plugin-header credits: '+'; '.join(e['included_header_credits'])]
        if e['perdition_integration']:lines+=['  '+e['perdition_integration']]
        if not e['authors'] and not e['included_header_credits']:lines+=['  Original mod author: not yet verified from the available sources.']
        if e['source_url']:lines+=['  Source: '+e['source_url']]
        for a in e['linked_contributors']:lines+=['  Contributor linked by original description: '+a['name']+' - '+a['url']]
        lines+=['']
    doc=SETUP/'Documentation';doc.mkdir(exist_ok=True)
    (doc/'Credits.txt').write_text('\r\n'.join(lines),encoding='utf-8')
    (doc/'credits.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    md=['# Perdition Sector credits','']+data['project_credits']+['']+data['notes']+['','## Tools and platform','']
    for e in extras:md+=['- ['+e['mod']+']('+e['url']+') - '+', '.join(e['authors'])]
    for e in output:
        md+=['','## '+e['mod'],'',e['profile_state']+'.']
        if e['authors']:md+=['','Original creator credit: '+'; '.join(e['authors'])+'.']
        if e['included_header_credits']:md+=['','Included plugin-header credits: '+'; '.join(e['included_header_credits'])+'.']
        if e['perdition_integration']:md+=['',e['perdition_integration']+'.']
        if not e['authors'] and not e['included_header_credits']:md+=['','Original author: not yet verified from the available sources.']
        if e['source_url']:md+=['','[Original source page]('+e['source_url']+').']
        for a in e['linked_contributors']:md+=['','Contributor linked by the original description: ['+a['name']+']('+a['url']+').']
    (HERE/'Public/CREDITS.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    stats={'modlist_entries':len(output),'entries_with_creator_or_header_credit':sum(bool(e['authors'] or e['included_header_credits']) for e in output),
           'entries_with_source_link':sum(bool(e['source_url']) for e in output),'linked_contributors':sum(len(e['linked_contributors']) for e in output),
           'entries_with_local_integration_credit':sum(bool(e['perdition_integration']) for e in output),'web_author_records':len(facts)}
    (HERE/'credits_validation.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(json.dumps(stats))

if __name__=='__main__':main()
