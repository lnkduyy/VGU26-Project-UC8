"""Stop state for the state machine. Pure Python, no ROS."""


class HoldGate:
    def __init__(self):
        self._reason = ""

    @property
    def holding(self):
        return bool(self._reason)

    @property
    def reason(self):
        return self._reason

    def enter(self, outcome, planners):
        if not self._reason:  # keep the first reason
            self._reason = f"{outcome} (planners tried: {', '.join(planners)})"

    def reset(self):
        was_holding = self.holding
        self._reason = ""
        return was_holding
