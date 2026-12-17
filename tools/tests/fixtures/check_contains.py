"""Exit 0 iff FILE contains WORD (toy checker for the verify_claims tests)."""
import sys
path, word = sys.argv[1], sys.argv[2]
ok = word in open(path).read()
print("found" if ok else "missing: %s" % word)
sys.exit(0 if ok else 1)
