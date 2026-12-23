"""Sound for engine videos: voice chain, original music written in code, synthesized SFX on visual hits, ducking, -14 LUFS master.

    A = Mix(dur)                                   # seconds
    A.voice(np_array_48k_mono)                     # or A.voice_file('voice.m4a', cut_segments=None)
    A.music(bpm=96, chords='Am F C G', style='pad+pluck', level=-18)
    A.whoosh(t), A.pop(t, f0), A.chime(t, midi), A.click(t), A.boom(t), A.crowd(t0, t1, cheers=[...])
    A.master('audio.wav')  -> prints integrated loudness, LRA, peak and the voice/music/sfx levels

Levels follow the house rules: music about 18 dB under the voice and ducked by it, SFX about 21 dB under (whooshes quieter still),
alimiter 0.89, two-pass loudnorm to -14 LUFS / TP -1.5, audio padded/trimmed to the video length with a short fade.
"""
import json, subprocess, tempfile, os
import numpy as np

SR = 48000
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
VOICE_CHAIN = ('highpass=f=85,afftdn=nr=8:nf=-45,equalizer=f=3500:t=q:w=2:g=-1.5,equalizer=f=6500:t=q:w=3:g=-2.5,'
               'equalizer=f=3000:t=q:w=1.2:g=1.5,acompressor=threshold=-20dB:ratio=2:attack=8:release=120:makeup=3,alimiter=limit=0.89')


def midi_f(m): return 440*2**((m-69)/12)


def chord(name, octave=4):
    """'Am' 'F' 'C#m' 'G7' -> list of midi notes (root position triad, 7th if asked)."""
    root = NOTE[name[0]]+(1 if len(name) > 1 and name[1] == '#' else -1 if len(name) > 1 and name[1] == 'b' else 0)
    rest = name[1:].lstrip('#b'); minor = rest.startswith('m') and not rest.startswith('maj'); base = 12*(octave+1)+root
    notes = [base, base+(3 if minor else 4), base+7]
    if '7' in rest: notes.append(base+(11 if 'maj' in rest else 10))
    return notes


def load(path, sr=SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(float)


def ffilter(x, af):
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, 'a.f32'), os.path.join(d, 'b.f32'); x.astype(np.float32).tofile(a)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', a, '-af', af, '-ar', str(SR), '-f', 'f32le', b], check=True)
        return np.fromfile(b, np.float32).astype(float)


def norm(x, rms): return x*rms/(np.sqrt((x**2).mean())+1e-12)
def db(x): return 20*np.log10(np.sqrt((x**2).mean())+1e-12)


class Mix:
    def __init__(self, dur, seed=7):
        self.dur = dur; self.N = int((dur+.4)*SR); self.v = np.zeros(self.N); self.mus = np.zeros(self.N); self.fx = np.zeros(self.N); self.amb = np.zeros(self.N)
        self.rng = np.random.default_rng(seed); self.has_voice = False

    # ---- helpers
    def _add(self, buf, t0, w, g=1.):
        i0 = int(t0*SR)
        if i0 < 0: w = w[-i0:]; i0 = 0
        j = min(len(w), len(buf)-i0)
        if j > 0: buf[i0:i0+j] += w[:j]*g

    # ---- voice
    def voice(self, x, chain=True):
        x = np.clip(np.asarray(x, float), -1.2, 1.2)
        if chain: x = ffilter(x, VOICE_CHAIN)
        self.v = np.pad(x, (0, max(0, self.N-len(x))))[:self.N]; self.has_voice = bool(np.abs(self.v).max() > 1e-4); return self

    def voice_file(self, path, segments=None, xfade=.012):
        """segments: [(src_in, src_out, out_time), ...] from words.tighten() to cut pauses; None = whole file."""
        a = load(path)
        if segments:
            out = np.zeros(self.N)
            for s0, s1, o in segments:
                x = a[int(s0*SR):int(s1*SR)].copy(); n = int(xfade*SR)
                if len(x) > 2*n: x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
                self._add(out, o, x)
            a = out
        return self.voice(a)

    # ---- music (original, written in code)
    def music(self, bpm=96, chords='Am F C G', style='pad+pluck', level=-18, octave=4, swing=0.):
        """style: any of 'pad', 'pluck', 'bass', 'kick', 'hat' joined with '+'. One chord per bar (4 beats)."""
        b = 60/bpm; prog = [chord(c, octave) for c in chords.split()]; st = style.split('+')
        for bar in range(int(self.dur/(b*4))+2):
            c = prog[bar % len(prog)]; t0 = bar*b*4; L = int(b*4*SR); tt = np.arange(L)/SR
            if 'pad' in st:
                env = np.minimum(1, tt/.6)*np.minimum(1, (b*4-tt)/.6)
                for m in c: self._add(self.mus, t0, (np.sin(2*np.pi*midi_f(m)*tt)+.3*np.sin(2*np.pi*midi_f(m)*2*tt))*env*.05)
            if 'pluck' in st:
                for s, m in enumerate([c[0], c[1], c[2], c[1]]*2):
                    t2 = np.arange(int(.5*SR))/SR; self._add(self.mus, t0+s*b/2+(swing*b/2 if s % 2 else 0), np.sin(2*np.pi*midi_f(m+12)*t2)*np.exp(-t2*7)*.06)
            if 'bass' in st:
                for s in range(4):
                    t2 = np.arange(int(b*.9*SR))/SR; self._add(self.mus, t0+s*b, np.sin(2*np.pi*midi_f(c[0]-12)*t2)*np.exp(-t2*3)*.09)
            if 'kick' in st:
                for s in range(4):
                    t2 = np.arange(int(.3*SR))/SR; self._add(self.mus, t0+s*b, np.sin(2*np.pi*(50+90*np.exp(-t2*30))*t2)*np.exp(-t2*12)*.25)
            if 'hat' in st:
                for s in range(8):
                    t2 = np.arange(int(.05*SR))/SR; n = self.rng.standard_normal(len(t2)); n = n-np.convolve(n, np.ones(4)/4, 'same')
                    self._add(self.mus, t0+s*b/2+b/4, n*np.exp(-t2*90)*.05)
        self.music_level = level; return self

    # ---- SFX (all quiet; each one sits exactly on a visual hit)
    def whoosh(self, t0, d=.45, g=1.):
        L = int(d*SR); tl = np.arange(L)/SR; env = np.sin(np.pi*tl/d)**2
        self._add(self.fx, t0, np.convolve(self.rng.standard_normal(L), np.ones(14)/14, 'same')*env*.5*g*.6)   # whooshes kept extra quiet
    def pop(self, t0, f0=900, g=1.):
        tl = np.arange(int(.12*SR))/SR; self._add(self.fx, t0, np.sin(2*np.pi*(f0-900*tl)*tl)*np.exp(-tl*30)*.45*g)
    def chime(self, t0, m=76, g=1.):
        tl = np.arange(int(1.1*SR))/SR; fr = midi_f(m)
        self._add(self.fx, t0, (np.sin(2*np.pi*fr*tl)+.4*np.sin(2*np.pi*fr*2.76*tl)*np.exp(-tl*6))*np.exp(-tl*3.4)*.22*g)
    def click(self, t0, g=1.):
        tl = np.arange(int(.03*SR))/SR; self._add(self.fx, t0, np.sin(2*np.pi*2200*tl)*np.exp(-tl*180)*.5*g)
    def tick(self, t0, g=1.):
        tl = np.arange(int(.02*SR))/SR; self._add(self.fx, t0, np.sin(2*np.pi*3400*tl)*np.exp(-tl*260)*.35*g)
    def boom(self, t0, g=1.):
        tb = np.arange(int(.6*SR))/SR; self._add(self.amb, t0, np.sin(2*np.pi*(42+30*np.exp(-tb*9))*tb)*np.exp(-tb*5)*2.2*g)
    def typing(self, t0, t1, rate=11, g=1.):
        t = t0
        while t < t1: self.tick(t, .5*g*(.7+.6*self.rng.random())); t += 1/rate*(.7+.6*self.rng.random())
    def crowd(self, t0, t1, cheers=(), g=1.):
        L = int((t1-t0+.3)*SR); nz = self.rng.standard_normal(L); band = np.convolve(nz, np.ones(6)/6, 'same')-np.convolve(nz, np.ones(60)/60, 'same')
        tl = np.arange(L)/SR; env = np.minimum(1, tl/.25)*np.clip((t1-t0-tl)/.15, 0, 1)*.55
        for tc in cheers: env = env+.6*np.exp(-((tl-(tc-t0+.2))/.35)**2)*(tl < t1-t0)
        self._add(self.amb, t0, band*env*g)

    def scribble(self, t0, t1, g=1.):
        """Pen / pencil drawing on paper: bright noise with a fast irregular stroke rhythm."""
        L = int(max(.03, t1-t0)*SR); tl = np.arange(L)/SR; n = self.rng.standard_normal(L)
        hp = n-np.convolve(n, np.ones(5)/5, 'same'); rate = 13+5*np.sin(tl*7.3)
        env = (.55+.45*np.sin(2*np.pi*np.cumsum(rate)/SR)**2)*np.minimum(1, tl/.02)*np.minimum(1, np.maximum(0, (t1-t0-tl)/.03))
        self._add(self.fx, t0, hp*env*.35*g)
    def rumble(self, t0, t1, g=1.):
        """Low city/traffic bed (filtered noise), fades in and out."""
        L = int((t1-t0)*SR); n = self.rng.standard_normal(L); lp = np.convolve(n, np.ones(120)/120, 'same'); md = np.convolve(n, np.ones(30)/30, 'same')-lp
        tl = np.arange(L)/SR; env = np.minimum(1, tl/.4)*np.minimum(1, np.maximum(0, (t1-t0-tl)/.4)); self._add(self.amb, t0, (lp*3+md*.6)*env*g)
    def riser(self, t0, t1, g=1.):
        """Rising tone + noise that builds to t1 (put a boom or pop exactly at t1)."""
        d = t1-t0; L = int(d*SR); tl = np.arange(L)/SR; f = 80+600*(tl/d)**2; ph = 2*np.pi*np.cumsum(f)/SR
        n = np.convolve(self.rng.standard_normal(L), np.ones(8)/8, 'same')
        self._add(self.fx, t0, (np.sin(ph)*.5+n*.5*(tl/d))*(tl/d)**2*np.minimum(1, (d-tl)/.05)*.5*g)
    def passby(self, t0, g=1., d=.9):
        """A car passing the camera: noise swell with a falling pitch-like filter sweep."""
        L = int(d*SR); tl = np.arange(L)/SR; x = tl/d; env = np.exp(-((x-.5)/.18)**2)
        n = self.rng.standard_normal(L); k = np.convolve(n, np.ones(6)/6, 'same')*(1-x)+np.convolve(n, np.ones(24)/24, 'same')*x*2
        self._add(self.fx, t0-d/2, k*env*.6*g)

    # ---- master
    def master(self, out, music_db=None, sfx_db=-21, amb_db=-19, duck_music=.55, duck_fx=.45, lufs=-14, tp=-1.5):
        music_db = getattr(self, 'music_level', -18) if music_db is None else music_db
        ref = np.sqrt((self.v[np.abs(self.v) > 1e-4]**2).mean()) if self.has_voice else 10**(-20/20)
        mus = norm(self.mus, ref*10**(music_db/20)) if np.abs(self.mus).max() > 0 else self.mus
        fx = norm(self.fx, ref*10**(sfx_db/20)) if np.abs(self.fx).max() > 0 else self.fx
        amb = norm(self.amb, ref*10**(amb_db/20)) if np.abs(self.amb).max() > 0 else self.amb
        if self.has_voice:
            e = np.convolve(np.abs(self.v), np.ones(int(.12*SR))/int(.12*SR), 'same'); dk = np.clip(e/(ref*1.1), 0, 1)
        else: dk = np.zeros(self.N)
        mix = np.clip(self.v+mus*(1-duck_music*dk)+(fx+amb)*(1-duck_fx*dk), -1, 1)
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, 'mx.f32'); mix.astype(np.float32).tofile(src); base = ['ffmpeg', '-y', '-v', 'info', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', src]
            r = subprocess.run(base+['-af', f'alimiter=limit=0.89,loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
            js = json.loads(r[r.rindex('{'):r.rindex('}')+1]); D = self.dur
            af = (f"alimiter=limit=0.89,loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
                  f":measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,apad=whole_dur={D},atrim=0:{D},afade=t=out:st={max(0, D-.3):.3f}:d=0.3")
            subprocess.run(base[:1]+['-y', '-v', 'error']+base[4:]+['-af', af, '-ar', str(SR), '-ac', '2', out], check=True)
        o = subprocess.run(['ffmpeg', '-v', 'info', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
        pick = lambda key: [l.strip() for l in o.splitlines() if key in l][-1]
        rep = dict(I=pick('I:'), LRA=pick('LRA:'), peak=pick('Peak:'),
                   voice_db=round(float(db(self.v[np.abs(self.v) > 1e-4])), 1) if self.has_voice else None, music_db=round(float(db(mus)), 1) if np.abs(mus).max() > 0 else None,
                   sfx_db=round(float(db(fx[np.abs(fx) > 1e-4])), 1) if np.abs(fx).max() > 0 else None)
        print('audio:', rep); return rep
