"""All self-checks, three at a time: `python -X utf8 tools/run_tests.py`, or only the files named after it. Each one's words stay together,
those that failed are named at the end."""
import os, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

LONGEST=1200  # seconds: one that hangs is named, before GitHub ends the job (30 min) without a word about it. test_film.py has needed 690 on a slow Windows machine

def run(test):
    """A TEMP of its own: some parts of Slate write files with fixed names there. The words go to a file: a program left behind would hold a pipe open."""
    with tempfile.TemporaryDirectory(prefix="slate_run_",ignore_cleanup_errors=True) as own:
        said=Path(own)/"said.txt"; tmp=Path(own)/"tmp"; tmp.mkdir(); t=time.monotonic()
        with said.open("wb") as out:
            try: code=subprocess.run([sys.executable,"-X","utf8",test],stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,timeout=LONGEST,env={**os.environ,"TMPDIR":str(tmp),"TEMP":str(tmp),"TMP":str(tmp)}).returncode
            except subprocess.TimeoutExpired: code=f"no end after {LONGEST} s"
        return code,time.monotonic()-t,said.read_text(encoding="utf-8",errors="replace")

if __name__=="__main__":
    tests=sys.argv[1:] or sorted(map(str,(Path(__file__).parents[1]/"backend").glob("test_*.py"))); bad=[]
    assert tests,"no tests found"
    with ThreadPoolExecutor(3) as pool:
        for f in as_completed(at:={pool.submit(run,t): Path(t).name for t in tests}):
            code,sec,said=f.result(); print(f"::group::{at[f]} ({sec:.0f} s)\n{said.rstrip()}\n::endgroup::",flush=True)
            if code: bad.append(at[f]); print(f"::error::{at[f]} failed ({code})",flush=True)
    print(f"{len(tests)-len(bad)} of {len(tests)} passed",*(f"failed: {b}" for b in sorted(bad)),sep="\n"); sys.exit(bool(bad))
