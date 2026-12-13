"""Refresh the binary packer's release records from the asset receipts."""
from pathlib import Path
import hashlib
import json
import re

game=Path(__file__).resolve().parents[2]
def load(path):
    return json.loads((game/path).read_text('utf-8-sig'))
def save(path,data):
    (game/path).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
models=load('assets/models/origin.json')
builder=(game/'src/build_packs.c').read_text('utf8')
paths=sorted(set(re.findall(r'"(assets/(?:sea|models)/[^"]+\.(?:glb|png))"',builder)))
for name in paths:
    path=game/name
    external=path.name in ('sky.png','surfaces.png','relief.png')
    if path.suffix=='.glb':
        record=models[path.name]
        source={'script':record['recipe'].replace(chr(92),'/'),'split':record['split']}
    elif path.name in ('sky.png','spectrum.png'):
        record=load(path.with_suffix('.json'))
        source={'manifest':str(Path(name).with_suffix('.json').as_posix()),'original':record['source']}
    else:
        record={'sha256':load('assets/sea/materials.json')['outputs'][path.name]}
        source={'manifest':'assets/sea/materials.json','script':'tools/authoring/pack.cjs'}
    checksum=hashlib.sha256(path.read_bytes()).hexdigest()
    if checksum!=record['sha256']:
        raise ValueError('Update the source receipt before packaging '+name)
    info=dict(schema='last_light.asset.v1',asset=name,origin='sourced' if external else 'original',
        source=source,sha256=checksum,bytes=path.stat().st_size,redistribution_allowed=True,
        commercial_use=True,modification_allowed=True,publish=False)
    if external:
        info.update(license='CC0-1.0',license_url='https://polyhaven.com/license',attribution_required=False)
    else:
        info.update(license='Original project art; game-owned.',license_file='assets/ARTWORK.md')
    save(path.with_suffix('.provenance.json'),info)
save('assets/release_inputs.json',dict(schema='ai_studio.game_release_assets.v1',inputs=paths))
