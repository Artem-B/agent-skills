import importlib.util,pathlib,unittest
s=importlib.util.spec_from_file_location('h',pathlib.Path(__file__).with_name('no-shell-polling.py')); h=importlib.util.module_from_spec(s); s.loader.exec_module(h)
class T(unittest.TestCase):
    def test_seconds(self):
        for c,w in (('sleep 5',5),('sleep 2m; ls',120),('sleep 500; cat x',500),('for i in $(seq 55); do grep -q total $O && break; sleep 10; done; cat $O',550),
          ('until grep -q done log; do sleep 5; done',float('inf')),('while pgrep -f mut.py >/dev/null; do sleep 2; done; tail x',float('inf')),
          ('for i in 1 2 3; do curl -s x && break; sleep 2; done',6),('for i in {1..10}; do sleep 1; done; sleep 3',13),("cat > a.sh <<'E'\nsleep 900\nE\nbash a.sh",0),
          ('echo "sleep 900"',0),('sleep 905 & echo hi',0),('make -j8 && ./run',0),('for i in $(seq 40); do\n  [ -s f ] && break\n  sleep 4\ndone',160),('timeout 30 bash -c x; ls',0),("timeout 590 bash -c 'until [ -s f ]; do sleep 5; done'; cat f",590),
          ('export P="a:$P"\nuntil grep -q "x" f || [ $((i=i+1)) -gt 100 ]; do sleep 5; done',float('inf'))):
            self.assertEqual(h.seconds(c),w,c)
unittest.main()
