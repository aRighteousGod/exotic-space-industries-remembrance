"""Explicit route coverage, final-prototype dependency checks and flow sizing."""
from __future__ import annotations
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[4]
DISTRICTS = [
    'SCRAP RECEPTION', 'MACHINERY DISMANTLING', 'WATER / FUEL / RUBBLE',
    'SECONDARY FINDS', 'HOLMIUM PROCESSING', 'NEODYMIUM RECOVERY',
    'METAL RECOVERY', 'ELECTROMAGNETIC SCIENCE', 'UTILITIES / POWER',
]
IMPORTS = {'coal', 'ei-gold-ingot', 'ei-high-energy-crystal'}


def expected(product):
    amount = product.get('amount', (product.get('amount_min', 0) + product.get('amount_max', 0)) / 2)
    amount += product.get('extra_count_fraction', 0)
    shared = product.get('shared_probability', {'min': 0, 'max': 1})
    return amount * product.get('independent_probability', 1) * (shared['max'] - shared['min'])


def build(prototypes):
    recipes, entities = prototypes['recipes'], prototypes['entities']
    nodes = []

    def add(recipe, district, machine=None, key=None, aliases=None, rate=None):
        assert recipe in recipes, recipe
        spec = recipes[recipe]
        if not machine:
            prefs = ['recycler', 'ei-reclamation-furnace', 'ei-purifier', 'ei-advanced-crusher',
                     'ei-caster', 'electromagnetic-plant', 'chemical-plant', 'assembling-machine-3',
                     'ei-advanced-refinery', 'ei-coke-furnace', 'ei-arc-furnace', 'ei-excavator']
            machine = next((m for m in prefs if m in entities and set(spec['categories']) & set(entities[m].get('categories', {}))), None)
        assert machine, ('No machine', recipe)
        assert set(spec['categories']) & set(entities[machine].get('categories', {})), (recipe, machine)
        aliases = aliases or {}
        ingredients = [dict(i, net=aliases.get(i['name'], i['name'])) for i in spec['ingredients']]
        products = [dict(p, net=aliases.get(p['name'], p['name'])) for p in spec['products']]
        row = dict(id=key or recipe, recipe=recipe, district=district, machine=machine,
                   ingredients=ingredients, products=products, energy=spec['energy'], fixed_rate=rate)
        nodes.append(row)
        return row

    add('scrap-recycling', 1, rate=120)
    outer = ['seized-drive-unit', 'burnt-storm-regulator', 'crushed-control-cabinet',
             'buckled-traverse-carriage', 'stalled-pneumatic-controller']
    inner = ['gear-cassette', 'winding-pack', 'power-cradle', 'logic-rack',
             'structural-cage', 'lattice-cartridge', 'pressure-sequencer']
    for slug in outer + inner:
        add('ei-' + slug + '-recycling', 2)
    for slug in ['sealed-coolant-cassette', 'ruptured-insulation-pack', 'damaged-cold-store-cartridge',
                 'clogged-fuel-filter-drum', 'sealed-reserve-fuel-cartridge']:
        add('ei-' + slug + '-recycling', 3)
    for slug in ['saturated-ceramic-wick-water', 'waterlogged-mineral-felt-water', 'frozen-core-crushing',
                 'pitch-soaked-filter-cake-extraction', 'degraded-fuel-charge-stabilization',
                 'stabilized-fuel-cake-compaction', 'fused-refractory-rubble-sorting']:
        add('ei-' + slug, 3)
    add('ice-melting', 3)
    add('ei-solid-fuel-residual-oil', 3)
    for slug in ['fused-contact-strips-melting', 'scored-glass-scrap-melting',
                 'cracked-ceramic-spacers-washing', 'carbonized-sealant-recovery',
                 'spent-carbon-media-washing', 'fouled-steel-mesh-recycling']:
        add('ei-' + slug, 4)
    for slug in ['fused-contact-strips-melting', 'scored-glass-scrap-melting']:
        add('ei-' + slug, 4, machine='ei-plasma-heater', key='plasma-' + slug)
    add('ei-cast-glass', 4)
    for slug in ['fractured-field-assembly-recycling', 'ceramic-field-segments-crushing', 'magnetic-fines-washing']:
        add('ei-' + slug, 5)
    add('ei-excavator-running-fulgora', 5, rate=2.5 / 60 / .024)
    for slug in ['ore-crushing', 'pulp-conditioning', 'flotation']:
        add('ei-holmium-' + slug, 5, rate=2 / 60)
    for condition, filter_ in [(False, False), (False, True), (True, False), (True, True)]:
        lane = ('conditioned' if condition else 'ordinary') + ('-filtered' if filter_ else '-basic')
        aliases = {'ei-holmium-crude-liquor': 'ei-holmium-crude-liquor@' + lane,
                   'ei-holmium-conditioned-concentrate': 'ei-holmium-conditioned-concentrate@' + lane}
        if condition:
            add('ei-holmium-thermal-conditioning', 5, key=lane + '-conditioning', aliases=aliases,
                machine='ei-plasma-heater' if filter_ else 'ei-arc-furnace')
        add('ei-holmium-conditioned-leaching' if condition else 'ei-holmium-leaching', 5,
            key=lane + '-leaching', aliases=aliases)
        add('ei-holmium-filtration' if filter_ else 'holmium-solution', 5,
            key=lane + '-purification', aliases=aliases)
    add('ei-holmium-filter-manufacture', 5)
    add('ei-holmium-filter-regeneration', 5)
    for slug in ['damaged-magnet-core-crushing', 'damaged-magnet-core-refurbishment',
                 'pure-crushed-neodym', 'neodym-solution', 'molten-neodym', 'cast-neodym-ingot', 'magnet']:
        add('ei-' + slug, 6)
    for name in sorted(recipes):
        if name.startswith('ei-reclaim-'):
            add(name, 7)
    melts = ['ei-iron-scrap-melting', 'ei-steel-scrap-melting'] + [
        'ei-molten-' + metal + '-' + form for metal in ['iron', 'copper', 'steel'] for form in ['beam', 'mechanical-parts']]
    for name in melts:
        add(name, 7, machine='ei-arc-furnace')
        add(name, 7, machine='ei-plasma-heater', key='plasma-' + name)
    for metal in ['iron', 'copper', 'steel']:
        add('ei-cast-' + metal + '-ingot', 7)
    for name in ['holmium-plate', 'electrolyte', 'superconductor', 'accumulator', 'supercapacitor', 'electromagnetic-science-pack']:
        add(name, 8)
    for name in ['heavy-oil-cracking', 'ei-kerosene-cracking', 'light-oil-cracking', 'solid-fuel-from-light-oil',
                 'solid-fuel-from-heavy-oil', 'ei-benzol-coal-gas',
                 'sulfur', 'sulfuric-acid', 'ei-acidic-water-sulfur', 'ei-hydrofluoric-acid',
                 'ei-dirty-water-fluorite', 'ei-dirty-water-vent', 'ei-crushed-iron',
                 'ei-crushed-coal', 'ei-coke-advanced_coal', 'lubricant', 'ei-drill-fluid', 'ei-slag-crushing']:
        add(name, 9)
    # Boilers/pumps remain native entities, represented only in the material model.
    nodes.append(dict(id='boiler-water-steam', district=9, machine='boiler', energy=1,
                      ingredients=[dict(name='water', net='water', type='fluid', amount=60),
                                   dict(name='solid-fuel', net='solid-fuel', type='item', amount=.15)],
                      products=[dict(name='steam', net='steam', type='fluid', amount=60, temperature=165)], fixed_rate=None))
    nodes.append(dict(id='power-boiler',district=9,machine='boiler',energy=1,
                      ingredients=[dict(name='water',net='water',type='fluid',amount=60),dict(name='solid-fuel',net='solid-fuel',type='item',amount=.15)],
                      products=[dict(name='steam',net='steam@power-demo',type='fluid',amount=60,temperature=165)],fixed_rate=None,power_demo=True))
    nodes.append(dict(id='power-steam-engine',district=9,machine='steam-engine',energy=1,
                      ingredients=[dict(name='steam',net='steam@power-demo',type='fluid',amount=10)],products=[],fixed_rate=1,power_demo=True))
    produced = {p['net'] for n in nodes for p in n['products']}
    required = {p['net'] for n in nodes for p in n['ingredients']}
    assert required - produced - IMPORTS - {'scrap', 'heavy-oil'} == set(), required - produced - IMPORTS - {'scrap', 'heavy-oil'}

    # Reserve modest activity in every alternative. Most input is dismantled;
    # science production is sized after the mandatory demonstrations and utilities.
    materials = sorted(required | produced)
    sources = ['scrap', 'heavy-oil', *sorted(IMPORTS)]
    matrix = []
    for material in materials:
        row = []
        for n in nodes:
            gain = sum(expected(p) for p in n['products'] if p['net'] == material)
            loss = sum(p['amount'] for p in n['ingredients'] if p['net'] == material)
            row.append(loss - gain)
        row += [-1 if s == material else 0 for s in sources]
        matrix.append(row)
    bounds = []
    arrivals = Counter({p['name']: expected(p) * 120 for p in recipes['scrap-recycling']['products']})
    dismantlers = [n for n in nodes if n.get('recipe', '').endswith('-recycling') and n['id'] != 'scrap-recycling']
    pending = list(dismantlers)
    while pending:
        ready = [n for n in pending if n['ingredients'][0]['name'] in arrivals]
        if not ready:
            break
        for n in ready:
            available = arrivals[n['ingredients'][0]['name']]
            n['minimum_rate'] = available * .95
            for p in n['products']:
                arrivals[p['name']] += expected(p) * available
            pending.remove(n)
    for n in nodes:
        r = n.get('fixed_rate')
        bounds.append((r, r) if r is not None else (max(1 / 120, n.get('minimum_rate', 0)), None))
    bounds += [(120, 120), (0, None), (0, None), (0, None), (0, None)]
    objective = [0.02 if n['district'] != 9 else 1 for n in nodes] + [0, .0001, .01, 1, 2]
    result = linprog(objective, A_ub=matrix, b_ub=[0] * len(materials), bounds=bounds, method='highs')
    if not result.success:
        diagnostic = linprog(objective + [10000] * len(materials),
            A_ub=[row + [-1 if i == k else 0 for i in range(len(materials))] for k, row in enumerate(matrix)],
            b_ub=[0] * len(materials), bounds=bounds + [(0, None)] * len(materials), method='highs')
        if diagnostic.success:
            print('Missing steady-state supply:', [(m, round(v, 5)) for m, v in zip(materials, diagnostic.x[len(bounds):]) if v > .000001])
    assert result.success, result.message
    for n, rate in zip(nodes, result.x):
        n['rate'] = float(rate)
        # All machines use speed modules where allowed; this conservative capacity
        # estimate is checked against their actual effects during commissioning.
        p = entities[n['machine']]
        speed = p.get('crafting_speed', 1) or 1
        slots = p.get('module_inventory_size', 0) or 0
        # Native commissioning showed +37.5% per speed-3 module in this
        # profile, and the basic beacon has one slot. Use the observed large
        # excavator's conservative beacon contribution for every footprint.
        capacity = speed * (1 + .375 * slots + (.625 if slots else 0)) / n['energy']
        n['count'] = max(1, math.ceil(rate * 1.3 / capacity))
        if not n.get('recipe'):n['count']=1
    return dict(districts=DISTRICTS, nodes=nodes, imports=sorted(IMPORTS), sources=sources,
                material_balance={m: float(sum(a*b for a,b in zip(row,result.x))) for m,row in zip(materials,matrix)},
                scope='Native Fulgora scrap and excavator processing through electromagnetic science')


if __name__ == '__main__':
    path = ROOT / 'output/fulgora-scrap-campus'
    result = build(json.loads((path / 'prototypes.json').read_text()))
    (path / 'coverage.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(len(result['nodes']), 'recipe cells;', sum(n['count'] for n in result['nodes']), 'machines')
    print([(n['id'], round(n['rate'], 3), n['count']) for n in result['nodes'] if n['count'] > 2])
