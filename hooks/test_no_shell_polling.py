import importlib.util,json,pathlib,subprocess,sys,unittest
s=importlib.util.spec_from_file_location('h',pathlib.Path(__file__).with_name('no-shell-polling.py')); h=importlib.util.module_from_spec(s); s.loader.exec_module(h)
class T(unittest.TestCase):
    def test_seconds(self):
        for c,w in (('sleep 5',5),('sleep 2m; ls',120),('sleep 500; cat x',500),('for i in $(seq 55); do grep -q total $O && break; sleep 10; done; cat $O',550),
          ('until grep -q done log; do sleep 5; done',float('inf')),('while pgrep -f mut.py >/dev/null; do sleep 2; done; tail x',float('inf')),
          ('for i in 1 2 3; do curl -s x && break; sleep 2; done',6),('for i in {1..10}; do sleep 1; done; sleep 3',13),("cat > a.sh <<'E'\nsleep 900\nE\nbash a.sh",0),
          ('for n in 1 2; do for i in $(seq 58); do grep -q x $n && break; sleep 10; done; cat $n; done',1160),('while read f; do for i in 1 2; do sleep 1; done; done; sleep 3',float('inf')),('for i in 1 2; do if [ -s f ]; then for j in 1 2 3; do sleep 1; done; fi; done; sleep 1',7),
          ('echo "sleep 900"',0),('sleep 905 & echo hi',0),('make -j8 && ./run',0),('for i in $(seq 40); do\n  [ -s f ] && break\n  sleep 4\ndone',160),('timeout 30 bash -c x; ls',0),("timeout 590 bash -c 'until [ -s f ]; do sleep 5; done'; cat f",590),
          ('export P="a:$P"\nuntil grep -q "x" f || [ $((i=i+1)) -gt 100 ]; do sleep 5; done',float('inf'))):
            self.assertEqual(h.seconds(c),w,c)
    def test_stdin(self):
        def run(**i):
            o=subprocess.run([sys.executable,h.__file__],input=json.dumps(dict(tool_input=i)),capture_output=True,text=True,check=True).stdout
            return json.loads(o)['hookSpecificOutput'] if o else None
        c="python3 - <<'E'\nprint('a')\nE\ncat; wc -l </etc/hostname; echo end"
        for b in (False,True):
            u=run(command=c,run_in_background=b,timeout=9)['updatedInput']; self.assertEqual((u['run_in_background'],u['timeout']),(b,9))
        p=subprocess.Popen(['bash','-c',u['command']],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)   # stdin stays open, as in Claude Code
        try: self.assertEqual((p.wait(5),p.stdout.read()),(0,'a\n1\nend\n'))
        finally: p.kill(); p.stdin.close(); p.stdout.close()
        self.assertIsNone(run(command='ls | cat')); self.assertEqual(run(command='cat <x; sleep 60')['permissionDecision'],'deny')
unittest.main()
