"""Bounded gallery optimization over real engine metadata; no image inference."""
import json
import math
from ortools.sat.python import cp_model


def score(data):
    value = data.get('learned_score')
    if value is None: value = data.get('aggregate')
    return float(value) if isinstance(value, (int,float)) and math.isfinite(value) else 0.0


def optimize(rows, plan, target, requirements, pairs=None):
    if plan.get('truncated') or plan.get('oversize_groups'):
        raise ValueError('Incomplete engine grouping: selection stopped rather than omitting photographs.')
    if target < 1: raise ValueError('Gallery size must be at least one.')
    pairs = pairs or {}
    # Logical companions count once, represented by the chosen JPEG/primary.
    companions = {p for members in pairs.values() for p in members}
    representative = {p: primary for primary,members in pairs.items() for p in members}
    primary_rows = [r for r in rows if r['path'] not in companions]
    if not primary_rows or any(not r['data'] and r['decision']!='exclude' for r in primary_rows):
        raise ValueError('Some photographs have no analysis. Retry analysis, check RAW/JPEG pairs, or explicitly Exclude unreadable photographs before generating a gallery.')
    model = cp_model.CpModel()
    variables = {r['path']: model.new_bool_var(str(i)) for i,r in enumerate(primary_rows)}
    model.add(sum(variables.values()) == target)
    for row in rows:
        var = variables.get(representative.get(row['path'], row['path']))
        if var is None: raise ValueError('Pairing refers to an unavailable primary photograph.')
        if row['decision'] != 'auto': model.add(var == int(row['decision']=='keep'))
    data = {r['path']:json.loads(r['data']) if r['data'] else {} for r in primary_rows}
    for kind in ('people','scenes'):
        for key, minimum in requirements.get(kind, {}).items():
            minimum = int(minimum)
            if minimum < 0: raise ValueError('Coverage counts cannot be negative.')
            paths = [p for p,d in data.items() if (any(str(person['id'])==str(key) for person in d.get('persons',[]))
                     if kind=='people' else (str(key) in d.get('_scene_ids',[]) if str(key).startswith('scene:') else str(d.get('category'))==str(key)))]
            if len(paths) < minimum: raise ValueError(f'Not enough photographs for {kind} {key}: requested {minimum}, available {len(paths)}.')
            model.add(sum(variables[p] for p in paths) >= minimum)
    objective = [round(score(d)*100)*variables[p] for p,d in data.items()]
    preferred = set()
    for group in plan.get('groups',[]):
        preferred.update(group['plan']['keep_paths'])
        members = {representative.get(p['path'],p['path']) for p in group['photos']} & variables.keys()
        if len(members)<2: continue
        covered = model.new_bool_var('group_'+str(len(objective)))
        model.add_max_equality(covered,[variables[p] for p in members])
        # A group earns its variety reward only once; repeated photos must justify their score.
        objective.append(1500*covered)
    objective.extend(25*variables[p] for p in preferred if p in variables)
    model.maximize(sum(objective))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=15;solver.parameters.num_search_workers=1
    status=solver.solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        if status==cp_model.INFEASIBLE:
            raise ValueError('Gallery size, coverage, pairing or manual choices conflict. Adjust the requirements; your decisions are preserved.')
        raise ValueError('Selection reached its time limit without a feasible gallery. Reduce constraints and retry.')
    selected={p for p,v in variables.items() if solver.value(v)}
    reasons={p:('Your confirmed keeper' if next(r for r in primary_rows if r['path']==p)['decision']=='keep'
                else 'Selected for available ranking, coverage and variety') for p in selected}
    return selected,reasons,{'solver':solver.status_name(status),'seconds':solver.wall_time,'target':target,
                            'requirements':requirements,'optimal':status==cp_model.OPTIMAL}


def categorize(rows, plan, hints):
    data={r['path']:json.loads(r['data']) if isinstance(r['data'],str) else (r['data'] or {}) for r in rows}
    by_path={r['path']:r for r in rows}; uncertainties={}
    for group in plan.get('groups',[]):
        members=[by_path[p['path']] for p in group['photos'] if p['path'] in by_path]
        selected=[r for r in members if r['selected']]
        alternatives=[r for r in members if not r['selected'] and r['decision']!='exclude']
        for kept in selected:
            close=[r['path'] for r in alternatives if abs(score(data[r['path']])-score(data[kept['path']]))<=0.25]
            if close: uncertainties[kept['path']]=close
    for row in rows:
        d=data[row['path']]; hint=hints.get(row['path'],{})
        if row['reviewed'] or row['decision']!='auto':
            category='recommended' if row['selected'] else 'other'
        elif row['selected'] and (row['path'] in uncertainties or d.get('aggregate') is None or hint.get('has_better')):
            category='review'
        elif row['selected']: category='recommended'
        elif d.get('is_rejected') or (d.get('junk_kind') not in (None,'','not_junk')) or (d.get('quality_score') is not None and d['quality_score']<3):
            category='unsuitable'
        else: category='other'
        row['category']=category
        row['alternatives']=uncertainties.get(row['path'],[])
        row['review_reason']=('Similar-ranked alternatives could change this choice' if row['path'] in uncertainties
                              else 'The engine suggests a better shot' if hint.get('has_better') else 'Ranking information needs confirmation') if category=='review' else ''
    return rows
