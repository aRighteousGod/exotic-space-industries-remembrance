"""Extract auditable economic fields from the engine's pretty-printed data dump."""
import hashlib
import json
import mmap
import re
import sys
from pathlib import Path

def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def extract(path):
    fields = {
        'recipe': 'ingredients results categories main_product maximum_productivity allow_productivity allowed_effects auto_recycle recycle_to_ingredients_of energy_required enabled hidden surface_conditions',
        'technology': 'effects max_level',
        'quality': 'level module_productivity_multiplier',
        'module': 'effect category tier',
        'assembling-machine': 'crafting_categories module_slots allowed_effects effect_receiver fixed_recipe',
        'rocket-silo': 'crafting_categories module_slots allowed_effects effect_receiver fixed_recipe',
        'beacon': 'module_slots distribution_effectivity distribution_effectivity_bonus_per_quality_level profile allowed_effects',
        'furnace': 'crafting_categories module_slots allowed_effects effect_receiver',
    }
    out = {}
    with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        markers = list(re.finditer(rb'^  "([^"\n]+)":\s*\r?\n  \{',mm,re.M))
        for i,m in enumerate(markers):
            group = m[1].decode()
            if group not in fields:
                continue
            end = markers[i+1].start() if i+1<len(markers) else len(mm)
            entries = list(re.compile(rb'^    "([^"\n]+)":\s*\r?\n    \{',re.M).finditer(mm,m.end(),end))
            out[group] = {}
            for j,p in enumerate(entries):
                closing = mm.rfind(b'\n    }', p.end(), entries[j+1].start() if j+1<len(entries) else end)
                assert closing != -1
                value = json.loads(mm[p.end()-1:closing+6])
                row = {k:value[k] for k in fields[group].split() if k in value}
                if group=='recipe':
                    row['digest'] = digest(value)
                if group=='technology':
                    row['effects'] = [e for e in row.get('effects',[]) if e['type'] in ('change-recipe-productivity','unlock-recipe')]
                if group=='beacon' and 'profile' in row:
                    row['profile'] = row['profile'][:16]
                out[group][value['name']] = row
    assert out['recipe'] and out['technology'] and out['furnace']['recycler']
    return out

if __name__=='__main__':
    result = extract(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
    print({k:len(v) for k,v in result.items()})
