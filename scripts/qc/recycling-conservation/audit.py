"""Scan a finalized economy. All arithmetic is expected units per production craft."""
import argparse
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

EPSILON = 1e-7

def positive_uniform_mean(low, high, deduction, discrete):
    """E[max(X - deduction, 0)] for a uniform output range."""
    if low == high or deduction <= low:
        return max(0, (low + high) / 2 - deduction)
    if deduction >= high:
        return 0
    if discrete:
        first = max(low, math.floor(deduction) + 1)
        return (high - first + 1) * ((first + high) / 2 - deduction) / (high - low + 1)
    return (high - deduction) ** 2 / (2 * (high - low))

def expected(product, bonus=False, allow=True):
    item = product['type'] == 'item'
    if 'amount' in product:
        low = high = product['amount']
    else:
        low = product['amount_min']
        high = max(low, product['amount_max'])
    if item:
        low, high = int(low), int(high)
    interval = product.get('shared_probability', {})
    lo, hi = interval if isinstance(interval, list) else (interval.get('min', 0), interval.get('max', 1))
    chance = product.get('independent_probability', 1) * (hi - lo)
    extra = product.get('extra_count_fraction', 0)
    ignored = product.get('ignored_by_productivity', product.get('ignored_by_stats', 0)) if bonus and allow else 0
    return chance * ((1-extra) * positive_uniform_mean(low, high, ignored, item)
                     + extra * positive_uniform_mean(low+1, high+1, ignored, item))

def research_limits(data):
    totals = defaultdict(float)
    for name, tech in data['technology'].items():
        # Numbered technologies can start above level one.
        suffix = name.rsplit('-', 1)[-1]
        first = int(suffix) if suffix.isdecimal() else 1
        last = tech.get('max_level', first)
        levels = math.inf if last == 'infinite' else max(1, int(last)-first+1)
        for effect in tech.get('effects', []):
            if effect['type'] == 'change-recipe-productivity' and effect['change'] > 0:
                totals[effect['recipe']] += levels * effect['change']
    return totals

def audit(data, depth=4):
    recipes = data['recipe']
    research = research_limits(data)
    machines = defaultdict(list)
    for kind in ('furnace','assembling-machine','rocket-silo'):
        for machine, spec in data[kind].items():
            for category in spec.get('crafting_categories', []):
                machines[category].append(spec)

    def ceiling(name, recipe):
        limit = recipe.get('maximum_productivity', 3)
        # For module-eligible recipes, test the prototype ceiling as a stress bound.
        # For others include known machine base effects and explicit research.
        if recipe.get('allow_productivity', False):
            return limit
        native = max((m.get('effect_receiver', {}).get('base_effect', {}).get('productivity', 0)
                      for c in recipe.get('categories', ['crafting']) for m in machines[c]
                      if m.get('fixed_recipe', name) == name), default=0)
        return min(limit, max(0, native) + research[name])

    def quantities(recipe):
        return [(p['type']+':'+p['name'], expected(p),
                 expected(p, True, recipe.get('allow_productivity', False))) for p in recipe.get('results', [])]

    # Index all single-input recycler routes (custom names and batch sizes included).
    reverse = defaultdict(list)
    for name, recipe in recipes.items():
        inputs = recipe.get('ingredients', [])
        if 'recycling' not in recipe.get('categories', []) or len(inputs) != 1 or inputs[0]['type'] != 'item':
            continue
        amount = inputs[0]['amount']
        prod = ceiling(name, recipe)
        outputs = [(k, (base+prod*bonus)/amount) for k,base,bonus in quantities(recipe)]
        reverse['item:'+inputs[0]['name']].append((name, outputs))

    @lru_cache(maxsize=None)
    def best(product, target, remaining):
        kept = float(product == target)
        if not remaining:
            return kept
        return max([kept] + [sum(n * best(child,target,remaining-1) for child,n in outputs)
                             for _,outputs in reverse.get(product, ())])

    rows = {}
    for name, recipe in recipes.items():
        outputs = quantities(recipe)
        if not any(k in reverse for k,_,_ in outputs):
            continue
        inputs = defaultdict(float)
        for p in recipe.get('ingredients', []):
            inputs[p['type']+':'+p['name']] += p['amount']
        limit = ceiling(name, recipe)
        shared = {}
        cross = {target for k,_,_ in outputs for _,results in reverse.get(k, ())
                 for target,n in results if n > 0 and target not in inputs}
        for target, consumed in inputs.items():
            def recovery(hops):
                return (sum(base*best(k,target,hops) for k,base,_ in outputs),
                        sum(bonus*best(k,target,hops) for k,_,bonus in outputs))
            base, slope = recovery(1)
            chain_base, chain_slope = recovery(depth)
            if base == slope == chain_base == chain_slope == 0:
                continue
            held = sum(b+limit*s for k,b,s in outputs if k==target)
            shared[target] = dict(consumed=consumed, kept_without_recycling=held, at_zero=base, at_limit=base+limit*slope,
                                  break_even=(consumed-base)/slope if slope else None,
                                  chain_at_limit=chain_base+limit*chain_slope)
        rows[name] = dict(maximum=limit, shared=shared, absent_returns=sorted(cross))
    return rows

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('economy', type=Path, help='Compact snapshot from extract.py')
    parser.add_argument('output', type=Path)
    parser.add_argument('--depth', type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.depth <= 12:
        parser.error('depth must be between one and twelve recycler operations')
    rows = audit(json.loads(args.economy.read_text('utf-8')), args.depth)
    args.output.write_text(json.dumps(rows, indent=1, sort_keys=True, allow_nan=False), encoding='utf-8')
    print(f'{len(rows)} routes with a recyclable output')
