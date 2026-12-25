# Where Chrome is on this machine. The environment variable CHROME=/path/to/chrome wins.
import os,shutil,glob
def chrome():
    c=[os.environ.get('CHROME')]+[shutil.which(n) for n in('google-chrome','google-chrome-stable','chromium','chromium-browser')]+['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']+sorted(glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome'),reverse=True)
    return next((p for p in c if p and os.path.exists(p)),None)   # None: the browser that playwright brings itself (playwright install chromium)
