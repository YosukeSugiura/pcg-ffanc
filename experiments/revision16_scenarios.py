"""Rule 16 movement scenarios. This module does not run controllers."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'experiments')]
import verify_protocol_defs as D

# Sixteen spatial positions, including both endpoints: 15 steps of 0.02 m.
DISTANCE = {f'E-SW {cm:02d}cm': dict(D.cab, move_dx=cm / 100)
            for cm in (2, 5, 10, 20, 30, 60)}
SPEED = {f'E-SP {speed:g}mps': dict(D.SCEN['S5 src 30cm cont'], move_seconds=duration)
         for speed, duration in ((1.0, .3), (.5, .6), (.25, 1.2), (.125, 2.4))}
END_HOP = {'E-SP 1mps': 82, 'E-SP 0.5mps': 100,
           'E-SP 0.25mps': 138, 'E-SP 0.125mps': 213}
