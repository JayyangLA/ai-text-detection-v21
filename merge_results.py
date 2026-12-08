"""Join five archived detectors by sample ID, metadata and exact input hashes.

No inference. Original directions and development-oriented rules are separate.
Original files remain untouched; only submission_* derived JSONL files are written.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math

DETECTORS = ['fast_gpt2', 'roberta', 'desklib', 'radar', 'superannotate']
BASELINE = DETECTORS[:3]
NEW = DETECTORS[3:]


def digest(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def rows(path):
    return [json.loads(s) for s in path.read_text(encoding='utf8').splitlines() if s.strip()]


def index(items):
    result = {r['sample_id']: r for r in items}
    if len(result) != len(items):
        raise ValueError('Duplicate sample_id in an input')
    return result


def load(root):
    original = rows(root / 'results/final_results.jsonl')
    baseline = index(rows(root / 'results/scores.jsonl'))
    ext = root / 'extensions/detector_expansion'
    extra = {d: index(rows(ext / 'results' / (d + '_scores.jsonl'))) for d in NEW}
    gate = read(root / 'development/detector_gate.json')['rules']
    rules = read(ext / 'results/rules.json')['rules']
    assert len(original) == len(index(original)) == 900
    assert len(baseline) == 1100 and all(len(v) == 1100 for v in extra.values())
    tasks = {r['task_id'] for r in rows(root / 'data/tasks.jsonl') if r['split'] == 'test'}
    ai = [r for r in original if r['label'] == 1]
    human = [r for r in original if r['label'] == 0]
    assert len(tasks) == len(human) == 100 and len(ai) == 800
    assert {(r['task_id'], r['condition'], r['seed']) for r in ai} == {
        (t, c, s) for t in tasks for c in ['D', 'R', 'M', 'RM'] for s in [1729, 2718]}
    assert {r['task_id'] for r in human} == tasks
    for r in original:
        sid = r['sample_id']
        assert r['split'] == 'test' and digest(r['final_text']) == r['text_sha256']
        sources = [baseline[sid]] + [extra[d][sid] for d in NEW]
        for s in sources:
            for k in ['sample_id', 'task_id', 'split', 'condition', 'seed', 'label']:
                assert s[k] == r[k], (sid, k)
        assert baseline[sid]['text_sha256'] == r['text_sha256']
        assert baseline[sid]['final_text'] == r['final_text']
        for d in NEW:
            assert extra[d][sid]['views']['native_full']['submitted_text_sha256'] == r['text_sha256']
            for v in ['primary', 'matched']:
                assert extra[d][sid]['views'][v]['submitted_text_sha256'] == digest(baseline[sid]['views'][v]['observed_text'])
    return original, baseline, extra, gate, rules


def baseline_result(name, view, gate):
    score = view['scores'][name]
    rule = gate[name]
    assert math.isfinite(score)
    return {'score': score, 'score_direction': 'original_higher_is_AI',
            'threshold': rule['original_cutoff'], 'prediction': int(score > rule['original_cutoff']),
            'operator': '>', 'prediction_rule': 'human_calibrated_5pct_original_direction',
            'status': view['detection_status'],
            'submitted_text_sha256': digest(view['observed_text']),
            'development_oriented': {'sign': rule['sign'], 'score': score * rule['sign'],
                                     'threshold': rule['signed_cutoff'],
                                     'prediction': int(score * rule['sign'] > rule['signed_cutoff']),
                                     'direction_selected_on': 'development_D_only'}}


def extra_result(name, view_name, view, rules):
    score = view['score']
    assert math.isfinite(score)
    calibrated = rules[name][view_name]['human_calibrated_5pct']
    native = rules[name][view_name]['native_alert']
    return {'score': score, 'score_direction': 'official_AI_probability',
            'threshold': calibrated['cutoff'], 'prediction': int(score > calibrated['cutoff']),
            'operator': '>', 'prediction_rule': 'human_calibrated_5pct_official_direction',
            'status': 'success', 'submitted_text_sha256': view['submitted_text_sha256'],
            'processed_text': view['processed_text'],
            'preprocessing_changed': view['preprocessing_changed'],
            'native_category': view['native_category'],
            'native_alert': {**copy.deepcopy(native), 'prediction': int(score > native['cutoff'])},
            'input_chunks': copy.deepcopy(view['chunks'])}


def merge(root):
    original, base, extra, gate, rules = load(root)
    merged = []
    for row in original:
        sid = row['sample_id']
        result = {k: copy.deepcopy(v) for k, v in row.items() if k != 'detectors'}
        result['submission_schema'] = 'B21-five-detectors-v1'
        result['detector_view'] = 'primary'
        views = {}
        for v in ['primary', 'matched']:
            b = base[sid]['views'][v]
            assert b['detection_status'] == 'success'
            views[v] = {d: baseline_result(d, b, gate) for d in BASELINE}
            views[v].update({d: extra_result(d, v, extra[d][sid]['views'][v], rules) for d in NEW})
        result['detectors'] = views['primary']
        result['additional_detector_views'] = {
            'matched': views['matched'],
            'native_full': {d: extra_result(d, 'native_full', extra[d][sid]['views']['native_full'], rules) for d in NEW}}
        result['auxiliary_scores'] = {
            'likelihood_gpt2': copy.deepcopy(row['detectors']['likelihood_gpt2']),
            'development_oriented_likelihood_gpt2': copy.deepcopy(row['detectors']['calibrated_likelihood_gpt2'])}
        merged.append(result)
    return merged


def validate(root, items):
    """Check exported rows directly against archived raw scores and thresholds."""
    original, base, extra, gate, rules = load(root)
    out = index(items)
    assert len(out) == 900 and set(out) == {r['sample_id'] for r in original}
    comparisons = 0
    for old in original:
        r = out[old['sample_id']]
        for k, v in old.items():
            if k != 'detectors':
                assert r[k] == v, (old['sample_id'], k)
        assert set(r['detectors']) == set(DETECTORS)
        assert r['detector_view'] == 'primary'
        for view_name, records in [('primary', r['detectors']),
                                   ('matched', r['additional_detector_views']['matched']),
                                   ('native_full', r['additional_detector_views']['native_full'])]:
            assert set(records) == set(NEW if view_name == 'native_full' else DETECTORS)
            for d, entry in records.items():
                if d in BASELINE:
                    source = base[r['sample_id']]['views'][view_name]
                    assert entry['score'] == source['scores'][d]
                    assert entry['threshold'] == gate[d]['original_cutoff']
                    assert entry['submitted_text_sha256'] == digest(source['observed_text'])
                    oriented = entry['development_oriented']
                    assert oriented['score'] == entry['score'] * gate[d]['sign']
                    assert oriented['threshold'] == gate[d]['signed_cutoff']
                    assert oriented['prediction'] == int(oriented['score'] > oriented['threshold'])
                else:
                    source = extra[d][r['sample_id']]['views'][view_name]
                    assert entry['score'] == source['score']
                    assert entry['threshold'] == rules[d][view_name]['human_calibrated_5pct']['cutoff']
                    assert entry['submitted_text_sha256'] == source['submitted_text_sha256']
                    assert entry['input_chunks'] == source['chunks']
                    assert entry['processed_text'] == source['processed_text']
                    assert entry['native_category'] == source['native_category']
                    native = entry['native_alert']
                    assert native['cutoff'] == rules[d][view_name]['native_alert']['cutoff']
                    assert native['prediction'] == int(entry['score'] > native['cutoff'])
                assert math.isfinite(entry['score']) and entry['prediction'] == int(entry['score'] > entry['threshold'])
                comparisons += 1
        assert r['auxiliary_scores']['likelihood_gpt2'] == old['detectors']['likelihood_gpt2']
        assert r['auxiliary_scores']['development_oriented_likelihood_gpt2'] == old['detectors']['calibrated_likelihood_gpt2']
        for d in BASELINE:
            for k in ['score', 'threshold', 'prediction']:
                assert r['detectors'][d][k] == old['detectors'][d][k]
                assert r['detectors'][d]['development_oriented'][k] == old['detectors']['calibrated_' + d][k]
    return {'status': 'passed', 'rows': 900, 'ai_rows': 800, 'human_rows': 100,
            'five_primary_detectors_per_row': True, 'detector_view_records_checked': comparisons,
            'answer_metadata_unchanged': True, 'score_threshold_prediction_checks': True,
            'input_and_full_answer_hash_checks': True, 'new_inference_calls': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    target = args.root / 'results/submission_final_results.jsonl'
    ai_target = args.root / 'results/submission_ai_test_outputs.jsonl'
    if args.verify:
        result = rows(target)
    else:
        result = merge(args.root)
        validate(args.root, result)
        for p, subset in [(target, result), (ai_target, [r for r in result if r['label'] == 1])]:
            p.write_text(''.join(json.dumps(r, ensure_ascii=False, allow_nan=False) + '\n' for r in subset), encoding='utf8')
    receipt = validate(args.root, result)
    ai = rows(ai_target)
    assert ai == [r for r in result if r['label'] == 1]
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
