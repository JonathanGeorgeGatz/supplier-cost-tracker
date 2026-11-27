SUPPLIER COST-INCREASE TRACKER — free, offline, yours
Build It With AI — Episode 6
======================================================

WHAT THIS IS
One HTML file. Open Supplier_Cost_Tracker.html in any browser — Chrome,
Edge, Safari, Firefox. No install, no account, no internet needed. Your
purchase history never leaves the page: there is not a single network
request in the file, and the video shows it passing a test suite with all
network traffic blocked.

WHAT IT DOES
Drop in (or paste) your purchase history (date, supplier, item, qty, unit, total_paid —
the columns most accounting exports already have) and it shows you:
  · which supplier costs rose, by how much, and SINCE WHEN — each step
    dated to the first purchase at the new level
  · what each increase costs you per year at the volumes you actually buy
  · the quiet ones: pack shrinks (a case of 500 that becomes a case of
    450 at the same price) and sub-threshold creep
  · moves too recent to confirm, labelled PROVISIONAL instead of hidden
  · for the things you sell (optional second tab): your margin then, your
    margin now, and the two honest repricing answers — hold the dollars,
    or hold the rate
Click any item to see the exact purchases behind its numbers. Nothing on
the dashboard is unexplainable.

HOW TO USE IT
1. Open the file. Click "Try the sample business" to see it working.
2. Export your purchases from your accounting software as CSV with the
   six columns above. Units are written like: bag-50lb, case-25lb,
   case-450, flat-30ct, qt, each. Rows the tool cannot read are refused
   and listed by line — it never guesses.
3. Optional: fill the products tab (product, price, units_sold_per_month,
   ingredients in base units like "flour_bread:0.18; butter_unsalted:0.155")
   to get the margin table.

WHAT IT IS NOT
It does not connect to your accounting system, does not manage purchase
orders, and does not know your negotiated contracts. If you need
purchasing, inventory and supplier management in one system with support,
that is what inFlow, Katana and Precoro sell, and they are real products —
the video quotes their prices. This file answers one question those
systems bury: who is quietly costing you more than last year, and what
should your prices be because of it.

FILES IN THIS BUNDLE
  Supplier_Cost_Tracker.html   the tool (this is everything)
  CLAUDE_PROMPT.txt            all three prompts, word for word
  independent_checker.py       a second implementation in Python — run it
                               on your own CSV to verify the tool's math:
                               python3 independent_checker.py
  sample_purchases.csv         the fictional Marigold Bakehouse history
  sample_products.csv          its products and recipes
  START_HERE.txt               the one-minute version of this file

Everything here is fictional sample data (Marigold Bakehouse and its
suppliers do not exist). This is not accounting or pricing advice; it is
arithmetic you can check — the checker is included so you can.
