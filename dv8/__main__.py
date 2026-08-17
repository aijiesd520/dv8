"""python -m dv8  -> same as python -m dv8.capture"""

from .capture import main

if __name__ == "__main__":
    raise SystemExit(main())
