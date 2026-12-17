"""WinterCare AI decision-support engine.

Rule-based and scoring algorithms written as pure functions (no database access), so each
one can be unit-tested on its own and explained factor by factor:

- classifier: free-text donation description -> structured items, conditions, consistency checks
- coldwave:   night-time low forecast -> cold-wave outlook by IMD's criteria (Cold-Wave Radar)
- priority:   relief request (+ its city's forecast) -> priority score 0-100, level, factors, caveats
- matching:   open needs + available stock -> ranked, explained allocation recommendations
- request_parser: a request said or typed in Hindi, Hinglish or English -> a draft request form
- appeals:   every city's forecast + open needs + stock -> cold-wave appeals: what each city at
             risk will still be short of, in English and Hindi (the nightly cold-wave watch)

The AI only recommends. Every allocation is approved by a human administrator.
"""

# rules-v2: the priority's winter factor uses the cold-wave forecast (coldwave.py).
# rules-v3: adds the Hindi / Hinglish / English request parser (request_parser.py).
# rules-v4: adds the cold-wave early warning and its appeals (appeals.py).
ENGINE_VERSION = "rules-v4"
