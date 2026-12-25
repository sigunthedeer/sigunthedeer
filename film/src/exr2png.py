import sys, numpy as np
from look import load, grade, save
save(sys.argv[2], grade(load(sys.argv[1]), exposure=float(sys.argv[3]) if len(sys.argv)>3 else 1.0))
