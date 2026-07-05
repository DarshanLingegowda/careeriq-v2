---
name: salary-bench
description: |
  Benchmarks compensation for a role using public market data.
  Returns salary ranges, total comp breakdown, and negotiation strategy.
  Use when user wants to know market rate, evaluate an offer, or prepare to negotiate.
  Triggers on: "salary", "compensation", "how much should I earn", "negotiate my offer",
  "is this offer fair", "market rate", "pay range", "total comp".
  Do NOT use for CV editing, interview prep, or JD parsing.
version: 1.0.0
allowed-tools: get_salary_data, generate_negotiation_brief, search_web
---

# Salary Benchmarking Skill

## When to use
- User wants to know market rate for a role
- Evaluating whether a specific offer is fair
- Preparing negotiation strategy and talking points

## When NOT to use
- CV optimisation (use cv-optimizer)
- Interview preparation (use star-story-gen or mock-interview)

## Workflow
1. Extract role, company, location, seniority from session state or ask user
2. Call get_salary_data with role parameters
3. Supplement with web search for role-specific data (Glassdoor, Levels.fyi)
4. Break down total compensation:
   - Base salary (min / median / max)
   - Bonus (% of base)
   - Equity (RSU/ESOP if applicable)
   - Benefits estimate (insurance, PTO, learning budget)
5. If user has a specific offer, compare it to market and flag gap
6. Generate negotiation brief with opening ask, target, walk-away floor
7. Provide 4 negotiation talking points (cite specific data)

## Output format
```
## Salary Benchmark: [Role] at [Company]

| Component     | Min       | Median    | Max       |
|---------------|-----------|-----------|-----------|
| Base salary   | [amount]  | [amount]  | [amount]  |
| Bonus         | [%]       | [%]       | [%]       |
| Total cash    | [amount]  | [amount]  | [amount]  |

**Data sources:** Glassdoor, Levels.fyi, LinkedIn Salary

## Negotiation Strategy
- Opening ask: [amount]
- Target: [amount]
- Walk-away floor: [amount]

## Talking Points
1. ...
2. ...
```

## Anti-patterns to avoid
- NEVER advise user to disclose current salary
- NEVER suggest accepting first offer without negotiating
- Don't give ranges without citing sources
- Don't advise on equity without flagging vesting risk
- Mark all figures as [estimated] when not from verified live sources
