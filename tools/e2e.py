"""Current acceptance suite. Original selectors are retained at the P1 checkpoint."""
import os,sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
runpy.run_module('verify_room',run_name='__main__')
