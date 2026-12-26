"""Data shared by several plotting scripts."""

from plotlib import *

COST = ("base", "coal", "power", "carbon", "re", "bat", "h2", "ccs")
X = {k: money(r, "LCOM", *COST) for k, r in table("SI_cases", "case").items()}
CLS = [("base", "Existing plant & other", PAL["base"]), *[k for k in C8 if k[0] in COST[1:]]]
C6 = [k for k in CLS if k[0] not in ("power", "ccs")]
X3, W3 = (0.072, 0.402, 0.732), 0.252
TCAP = "Limit of carbon intensity (t CO$_2$e/t)"
