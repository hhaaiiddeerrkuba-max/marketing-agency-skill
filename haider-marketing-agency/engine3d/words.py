"""Word timings: SRT (1 word per cue, e.g. Scriptivox export max_words=1) -> word list, pause tightening, phrases.

    W = words.from_srt('words.srt', display={'19': '١٩', '100000': '١٠٠٠٠٠'})
    W2, segs, dur = words.tighten(W, max_gap=.30, keep=.16)    # cut long pauses; segs feed audio.Mix.voice_file(path, segs)
    P = words.phrases(W2, max_words=6)                         # [(first, last), ...] for Captions
    words.find(W2, 'مساري')  -> index of the first word that contains it (use word times, never guessed seconds)

Every visual event is placed at W[i]['s'] (start of the spoken word) +- a small offset. Keep the transcript's dialect;
fix display spelling only. Numbers can be shown with Arabic-Indic digits through `display`.
"""
import re


def _ts(s):
    h, m, r = s.strip().split(':'); sec, ms = r.replace('.', ',').split(','); return int(h)*3600+int(m)*60+int(sec)+int(ms)/1000


def from_srt(path, display=None):
    display = display or {}; out = []
    for blk in re.split(r'\n\s*\n', open(path, encoding='utf-8').read().strip()):
        l = [x for x in blk.split('\n') if x.strip()]
        if len(l) < 3 or '-->' not in l[1]: continue
        a, b = l[1].split('-->'); t = ' '.join(l[2:]).strip().rstrip('.،,؟!?')
        out.append(dict(t=display.get(t, t), s=_ts(a), e=_ts(b)))
    return out


def tighten(W, max_gap=.30, keep=.16, long_gap=2., long_keep=.45, lead=.10, tail=.08, last_tail=.55):
    """Shortens pauses longer than max_gap to `keep` (pauses over long_gap to long_keep). Returns (new words, segments, duration).
    segments = [(src_in, src_out, out_time)] - cut the voice with them so audio and word times stay in sync."""
    segs, out, ent = [], 0., []
    cur_in = W[0]['s']-lead
    for k, w in enumerate(W):
        if k:
            gap = w['s']-W[k-1]['e']
            if gap > max_gap:
                kp = long_keep if gap > long_gap else keep; se = W[k-1]['e']+kp/2
                segs.append((cur_in, se, out)); out += se-cur_in; cur_in = w['s']-kp/2
        ent.append((k, len(segs)))
    se = W[-1]['e']+last_tail; segs.append((cur_in, se, out)); out += se-cur_in
    W2 = []
    for k, si in ent:
        a, b, o = segs[si]; w = W[k]; W2.append(dict(t=w['t'], s=o+w['s']-a, e=o+w['e']-a, src=k))
    return W2, segs, out


def phrases(W, max_words=6, gap=.28, breakers='،,.؟?!'):
    """Split into caption phrases by pauses, punctuation and length."""
    P, a = [], 0
    for i in range(len(W)):
        last = i == len(W)-1
        brk = last or (i-a+1 >= max_words) or (W[i+1]['s']-W[i]['e'] > gap) or (W[i]['t'][-1:] in breakers)
        if brk: P.append((a, i)); a = i+1
    return P


def find(W, needle, start=0):
    for i in range(start, len(W)):
        if needle in W[i]['t']: return i
    raise KeyError(needle)
