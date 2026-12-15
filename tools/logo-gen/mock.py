"""Stand-in for the lost tab mock: only the paths the generator modules read at import."""
import os, types
HERE = os.path.dirname(os.path.abspath(__file__))
DEV = HERE
tab = types.SimpleNamespace(ROOT=HERE)
