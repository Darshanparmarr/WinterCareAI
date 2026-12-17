"""WinterCare AI decision-support engine.

Rule-based and scoring algorithms written as pure functions (no database access), so each
one can be unit-tested on its own and explained factor by factor:

- classifier: free-text donation description -> structured items, conditions, consistency checks
- priority:   relief request -> priority score 0-100, level, weighted factors and caveats
- matching:   open needs + available stock -> ranked, explained allocation recommendations

The AI only recommends. Every allocation is approved by a human administrator.
"""

ENGINE_VERSION = "rules-v1"
