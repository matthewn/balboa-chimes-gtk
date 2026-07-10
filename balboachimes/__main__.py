"""
`python -m balboachimes` launches the settings UI.
"""

import sys

from .app import main

if __name__ == '__main__':
    sys.exit(main(sys.argv))
