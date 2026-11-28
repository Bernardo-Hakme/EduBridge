"""SecondChance diagnostic engine: graph helpers, adaptive rules and planner.

Rule sets are versioned (``app.engine.adaptive.RULES``); each session stores
the version it ran with. ``ENGINE_VERSION`` is the version of the default rule
set; ``ENGINE_RULES`` in the settings selects the one used for new sessions.
"""

ENGINE_VERSION = "2.0.0"
