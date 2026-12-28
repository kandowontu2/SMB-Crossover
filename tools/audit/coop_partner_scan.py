"""Measure real alternate selectors and preview tile mappings before P1 commits."""
def observe(text):
    hook=' qm.expectedP1='
    assert text.count(hook)==1
    return text.replace(hook,"""
 qm.preview={pieces={},pages={},flags={}}
 for i=0x200,0x2fc,4 do
  if r(i)>=144 and r(i)<240 then
   table.insert(qm.preview.pieces,{r(i),r(i+1),r(i+2),r(i+3)})
  end
 end
 for i=0,7 do
  table.insert(qm.preview.pages,r(0x147+i)+256*(r(0x73e0+i)&3))
 end
 for _,pair in ipairs({{0x7309,0x730b},{0x73dd,0x73df},{0x5fe0,0x5fef},{0x7ffc,0x7ffc}}) do
  for i=pair[1],pair[2] do
   if r(i)~=0 then qm.preview.flags[string.format('%04x',i)]=r(i) end
  end
 end
"""+hook)

def scan(names):
    from coop_private_probe import run
    from pathlib import Path
    import json
    path=Path('docs/qa/coop-partner-previews.json')
    result=run(guests=tuple(names),partner_scan=True)
    assert result['passed']
    data=json.loads(path.read_text()) if path.exists() else dict(candidate_SHA256=result['candidate_SHA256'],rows={})
    assert data['candidate_SHA256']==result['candidate_SHA256']
    for name,row in result['rows'].items():
        p=row['receipt']['qm']['preview']
        assert row['passed'] and p['pieces'],name
        data['rows'][name]=p
    path.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')

def missing(start):
    from coop_menu_matrix import PARTNERS
    from coop_leads import GROUPS
    names=[n for group in GROUPS.values() for n in group if n not in PARTNERS]
    assert len(set(names))==len(names)==102-len(PARTNERS)
    scan(names[start:start+15])
