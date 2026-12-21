"""Touchline retrieval diagnostic v1. Run with the project interpreter from repo root.
Synthetic paired fixtures. Tune only on dev. Inspect held-out results after freezing changes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

# Each topic has two competing reports. Three question styles share a gold passage.
TOPICS = """saved two penalties in the shootout|shootout penalties|Which keeper stopped spot kicks|Who prevented goals from the penalty mark
created chances through the middle with vertical passes|vertical passes|Who unlocked the central channel|How did they break lines down the centre
scored twice from corners and once from a free kick|goals from corners|How effective were set pieces|Who converted dead ball opportunities
kept possession with patient short passes|short passes|How did the team keep the ball|Who recycled play to slow the tempo
won aerial duels against the centre backs|aerial duels|Who dominated headers|Who beat defenders in the air
provided width with overlapping runs from fullback|overlapping runs|Who went outside the winger|How did the defence stretch play wide
pressed immediately after losing possession|losing possession|Who led the counterpress|How did they react to turnovers
received a second booking and was dismissed|second booking|Who saw red|Whose two cautions left ten players
retreated into a deep block to protect a narrow lead|deep block|How did they defend the advantage|Who dropped back to preserve the score
missed three clear chances from close range|clear chances|Who wasted sitters|Which finisher failed from a few yards
beat defenders by dribbling on the left wing|dribbling|Who excelled at take ons|Who went past opponents out wide
came off the bench to replace a holding midfielder up front|off the bench|Who was the attacking substitute|How did the coach add a forward
caught opposing strikers offside with a coordinated high line|offside trap|Who stepped up together|How did they trap runners beyond the defence
blocked a goalbound shot on the line with the keeper beaten|blocked shot|Who made a goal line clearance|Who rescued the beaten goalkeeper
switched play with long diagonal balls to the far flank|diagonal balls|Who changed the point of attack|How did they find the opposite wing
recovered from a hamstring injury and resumed full training|hamstring injury|Who rejoined practice after rehabilitation|Who was back with the squad after a thigh problem
picked up a fifth yellow card triggering a one match suspension|fifth yellow|Who will miss the next fixture through accumulation|Which player is banned for cautions
made a low cutback from the byline for the winning goal|low cutback|Who pulled the ball back for the winner|How was the decisive strike set up from the end line
intercepted passes in front of the back four|intercepted passes|Who screened the defence|Who read passing lanes ahead of the centre backs
carried the ball from defence into the final third|ball carries|Who progressed by running with possession|How did they advance from the back without passing
forced a turnover by trapping opponents near the touchline|touchline trap|Who pinned rivals against the sideline|Where did they squeeze the opposition to regain possession
equalised with a header in stoppage time|stoppage time|Who levelled late on|Who salvaged a draw with their head
distributed short goal kicks to evade the first press|short goal kicks|How did they build from the goalkeeper|Who played out from the back under pressure
won a penalty after being fouled inside the box|won a penalty|Who drew a foul in the area|Who earned a spot kick
scored a hat trick including a volley and two tap ins|hat trick|Who netted three times|Which scorer completed a treble""".splitlines()
NAMES = 'Vale Reed Silva Park Moss Cruz Ali Noor Dean Lin Bell Diaz Kim Shaw Fox Hall Gray King Bose Roy Dunn Cole Wood Lane Kent'.split()
MISSING = ['What was the attendance', 'How much was the transfer fee', 'Which referee officiated',
           'What was the xG total', 'How much was the weekly salary', 'Which stadium hosted the match',
           'Who won the league title', 'When does the contract expire', 'Which club sold the winger',
           'What was the final possession percentage']


def fixture():
    docs, cases = [], []
    for i, line in enumerate(TOPICS):
        event, *queries = line.split('|')
        split = 'dev' if i < 15 else 'holdout'
        for side, club in enumerate(['Aster', 'Birch']):
            player = NAMES[(i + 7*side) % len(NAMES)]
            day = ('Saturday', 'Sunday')[(side+i) % 2]
            idx = len(docs)
            docs.append(f'{day} match report for {club}. {player} {event}.')
            for style, q in zip(('keyword','paraphrase','time'), queries):
                query = (f'{club} {q}' if style == 'keyword' else
                         f'{q} for {club}?' if style == 'paraphrase' else f'{q} on {day}?')
                cases.append((split, style, query, idx))
    cases.extend(('dev' if i < 6 else 'holdout', 'missing', q+' for Aster?', None)
                 for i,q in enumerate(MISSING))
    return docs, cases


def score(rows):
    return {k: round(sum(r[k] for r in rows)/len(rows), 4)
            for k in ('hit1','hit3','rr3')} | {'n':len(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split', choices=['dev','holdout'], default='dev')
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--lexical-only', action='store_true')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd()
    if not (root/'retrieval.py').is_file():
        parser.error('Run from the Touchline repository root.')
    sys.path.insert(0, str(root))
    if args.baseline:
        import retrieval_baseline as retrieval
    else:
        import retrieval
    docs, cases = fixture()
    assert len(docs) == 50 and len(set(q for _,_,q,_ in cases)) == len(cases) == 160
    if not args.lexical_only and not retrieval.enabled:
        parser.error('Encoder missing. Set TOUCHLINE_ENCODER or use --lexical-only.')
    report = dict(version=1, split=args.split, documents=docs,
                  retrieval_sha256=hashlib.sha256(Path(retrieval.__file__).read_bytes()).hexdigest())
    for mode in (['lexical'] if args.lexical_only else ['lexical','hybrid']):
        rows = []
        for split, style, q, gold in cases:
            if split != args.split:
                continue
            hits = [int(j) for j,_,_ in retrieval.retrieve(q, docs, 3, mode=='hybrid')]
            row = dict(style=style, query=q, expected=gold, hits=hits)
            if gold is not None:
                rank = hits.index(gold)+1 if gold in hits else 0
                row.update(hit1=int(rank==1), hit3=int(rank>0), rr3=1/rank if rank else 0)
            rows.append(row)
        pos = [r for r in rows if r['expected'] is not None]
        neg = [r for r in rows if r['expected'] is None]
        summary = {'overall':score(pos), **{s:score([r for r in pos if r['style']==s])
                   for s in ('keyword','paraphrase','time')},
                   'unsupported_with_hits':sum(bool(r['hits']) for r in neg), 'unsupported_total':len(neg)}
        print(mode, json.dumps(summary, indent=2), flush=True)
        report[mode] = dict(summary=summary, queries=rows)
    with args.out.open('x') as f:
        json.dump(report, f, indent=2)


if __name__ == '__main__':
    main()
