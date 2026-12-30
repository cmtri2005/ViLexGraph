"""Regenerate the local UI fixtures from the thesis files, never from predictions."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent
def read(name):
    return [json.loads(line) for line in (root.parent.parent/'dataset'/name).read_text(encoding='utf8').splitlines()]
meta={r['id']:r for r in read('vilextime_meta.jsonl')}
rows=[]
for q in read('vilextime.jsonl'):
    m=meta[q['id']]
    rows.append(dict(id=q['id'],q=q['question'],date=q['as_of'],title=m['target']['law_id'],cite=q['citation'],group=q['group'],strategy=q['as_of_strategy'],answer=q['answer'],context=q['context'],active=q['answerable'],lineage=q['lineage_id'],version=q['version_id'],start=m['valid_from'],end=m['valid_to'],evidence=q['accepted_evidence'],url=m.get('source_url')))
assert len(rows)==len(meta)==len({x['id'] for x in rows})==706
assert len(set(x['q'] for x in rows))==196
(root/'src/samples.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
