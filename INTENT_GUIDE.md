# Intent labelling guide

Every training and test question is labelled with exactly one of these 11 intents.
When in doubt, apply the precedence order, then the subject rule.

## Core rule: the subject decides, not the metric or the filters

The intent is set by **what the answer is about** (the thing being listed, ranked or
described). The metric (sales, net/gross sales, returns, return %, discount, quantity)
never changes the intent, and filters (a period, a channel, a city used as a filter) don't either.

- "Which **product** sells most in Riyadh?" → PRODUCT_ANALYSIS (Riyadh is a filter)
- "Which **area** sells the most milk bread?" → REGION_ANALYSIS (milk bread is a filter)
- "Bad returns for milk bread" → PRODUCT_ANALYSIS
- "Return % by area" → REGION_ANALYSIS

## Precedence (first match wins)

1. IDENTITY_QUERY / SMALL_TALK
2. ACHIEVEMENT_ANALYSIS
3. TARGET_ANALYSIS
4. SALES_COMPARISON
5. The subject entity: SUPERVISOR → SALESMAN → CUSTOMER → PRODUCT → REGION
6. SALES_ANALYSIS (company-wide, no subject entity)

A greeting plus a business question is the business intent ("hi, sales in Abha?" → REGION_ANALYSIS).

## The 11 intents

| Intent | Covers | Schema columns | Examples |
|---|---|---|---|
| IDENTITY_QUERY | The assistant itself: who/what it is, who built it, what it can do, what data it sees, its limits | — | "what can you help me with?", "can you forecast?" |
| SMALL_TALK | Greetings, thanks, sign-offs, chit-chat with no business question | — | "thanks, that's all", "good morning" |
| SALES_ANALYSIS | Company-wide figures with no subject entity: total/net/gross sales, discount, quantity, orders, total returns, return %, a channel's sales, the company sales trend | gross_sales, discount, net_sales, qty, invoice_type, return_reason, channel_name | "net sales this month", "horeca sales in June", "total bad returns" |
| SALES_COMPARISON | Change between periods (growth, yoy/mom/qoq, vs, up/down) **and** comparing two or more entities with each other | — | "sales this month vs last month", "Riyadh vs Jeddah sales", "compare Imran and Suraj" |
| CUSTOMER_ANALYSIS | Customers/accounts/outlets: top, new, repeat, inactive/churned customers, sales per customer, customers who bought X | customer_code, customer_name | "top 10 customers", "which shops stopped ordering" |
| PRODUCT_ANALYSIS | Products and categories: best/worst sellers, product- or category-wise sales, returns by product/category | product_code, product_name, category_id, category_name | "best selling item", "tortilla category sales", "defective returns for milk bread" |
| REGION_ANALYSIS | Regions, sub-regions and areas: sales/returns by region or area, one area's performance | region_name, sub_region, location_name | "how is Abha doing", "sales by region", "worst area this month" |
| SALESMAN_ANALYSIS | Salesmen and routes: one salesman's sales, ranking salesmen, route-wise sales | salesman_code, salesman_name, route_code | "Imran's sales this week", "route 31227 sales", "top rep" |
| SUPERVISOR_ANALYSIS | Supervisors, Area Managers (ASM), Region Managers (RSM) and their teams | supervisor_*, asm_*, rsm_* | "which supervisor's team sold most", "how is the Dammam ASM doing" |
| TARGET_ANALYSIS | The target/quota/budget value itself: retail/SAP/overall target, monthly target, target qty, configured budget, budget return % | COMBINED_TARGETS_MV, target | "what is the retail target for June", "Imran's quota" |
| ACHIEVEMENT_ANALYSIS | Actual vs target: achievement %, hit/missed/exceeded, gap/shortfall, on track, budget vs actual, actual return % vs budget return % | COMBINED_TARGETS_MV, target | "did Jeddah hit its target", "achievement % by salesman" |

## Boundary rules

- **Target vs achievement**: asks for the planned number → TARGET; compares actual with the plan → ACHIEVEMENT.
  Achievement/target questions about a region, salesman or supervisor stay TARGET/ACHIEVEMENT.
- **Comparison**: any "A vs B" (two periods or two entities) → SALES_COMPARISON.
  A ranking of many entities ("rank all areas", "top 5 salesmen") is **not** a comparison → the entity's intent.
  A single-period trend ("sales trend this year") → SALES_ANALYSIS (or the entity's intent when it is for one entity).
- **Supervisor vs salesman**: managers, team leads, ASM/RSM, "X's team" → SUPERVISOR; reps, salesmen, routes → SALESMAN.
  A bare person's name with no cue word ("rohit sales") → SALESMAN, unless the resolver tags the person as a supervisor.
- **Subject vs mention**: "who handles <customer>" → SALESMAN; "where do we sell the most <product>" → REGION;
  "who supervises <salesman>" / "ASM for <area>" → SUPERVISOR; "what does <customer> buy most" → PRODUCT.
- **Returns and budgets**: company-wide returns, return value or return % → SALES_ANALYSIS; returns by product →
  PRODUCT; allowed / budgeted return % → TARGET; actual return % against the allowed one → ACHIEVEMENT.
- **Customer vs product**: "who bought X" → CUSTOMER; "how much X sold" → PRODUCT.
- **Region vs company**: a named place or "by region/area" → REGION; no place → SALES_ANALYSIS.
- **Channel**: a channel (Retail, HORECA, Wholesale, Export, Outlet & Catering, Takaful) is a filter →
  SALES_ANALYSIS unless another subject is asked about ("top horeca customers" → CUSTOMER).
- **Identity vs small talk**: about the assistant ("what are you") → IDENTITY; social ("how are you") → SMALL_TALK.
- **Capability questions that mention business words** ("can you show sales and targets?") → IDENTITY_QUERY.
- **Customer names that contain a city** ("Lulu Dammam") are customers, not areas.

## Names shared by two types

The resolver returns every candidate type (`hany ali` → salesman|supervisor, `al kharj` → area|customer,
`chicken tikka` → customer|product, `yousuf` → customer|salesman). Tags are evidence, never the answer:

- **The wording decides**: "how much did yousuf **sell**" → SALESMAN; "what did yousuf **buy from us**" →
  CUSTOMER; "hany ali's **team**" → SUPERVISOR; "chicken tikka **units sold**" → PRODUCT.
- **The wording cannot decide** ("hany ali this month", "chicken tikka this week"): training uses a split label
  (e.g. 50 / 50; a known area name leans 80 / 20 to REGION), so the model is unsure; the bot asks the user
  which one, using the resolver's candidate names.
- **A wrong tag never overrides clear wording**: "how much did mansoura mart buy from us" is CUSTOMER even if
  tagged area.
- Once the intent is known, the SQL step uses the matching column (SALESMAN → `salesman_name`).
