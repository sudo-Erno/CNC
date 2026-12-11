"""The historical HIWIN gantry study is disabled on the budget branch.

The original study bonds guide blocks to rails. Those assumptions do not model
end-supported round shafts, plain-bush clearance, or threaded-rod backlash.
The original model and reproducible study remain available on main.
"""

MESSAGE = (
    "Legacy bonded-HIWIN FEA is not valid for the round-shaft prototype; "
    "use main for this study. The budget prototype has no validated load rating."
)


def gantry_fea():
    raise RuntimeError(MESSAGE)


if __name__ == "__main__":
    raise SystemExit(MESSAGE)
