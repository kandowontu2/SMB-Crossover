"""Extend the three Celeste cues with no recurrence by 10800 frames."""
from study_celeste_census_1214 import ROOT,Original,H,inspect,json
def main():
    ref=json.loads((ROOT/'docs/qa/celeste-original-source-1212.json').read_bytes())
    raw=Original.Reference.ORIGINAL.read_bytes()
    assert H(raw)==ref['original_SHA256']
    rows=[inspect(raw,ref['music_symbols'],song,43200) for song in (23,25,13)]
    out=ROOT/'build/celeste-long-1214'
    out.mkdir(exist_ok=True)
    (out/'proof.json').write_text(json.dumps(dict(parent=H(raw),rows=rows,
        scope='Cartridge source, idle DMC. Repeat key covers driver RAM, row counter and mapper tags.'),indent=2)+'\n')
if __name__=='__main__':main()
