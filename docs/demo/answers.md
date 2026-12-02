# Demo answers

The demo questions, in the order the demo shows them, and the chat's answer to each over the English sample company (Globex Games, reference date in `data/globex/company.json`).

Answers from Claude Sonnet 5.5 (`claude-sonnet-5-5`), obtained through Claude Code subagents given the prompts the app builds; not through the app's `anthropic` backend, which has not been tried with an API key yet (#43). With the default local model (`qwen2.5:14b`) questions 1 to 4 get the same commitments; question 5 gets 3 or 4 of the 15 (README, "Known limitations").

## 1. What did Selma promise me?

```text
Whacking Day
- Selma Bouvier -> Frank Grimes: correct the enemy animations that cut off, 2026-10-13 (pending)
- Selma Bouvier -> Frank Grimes: redo the walk cycle of the basic enemy with the new design, 2026-10-19 (pending)
- Selma Bouvier -> Frank Grimes: deliver the boss animations for the demo, 2026-10-26 (pending)

Canyonero
- Selma Bouvier -> Frank Grimes: deliver the animation of the update's new motorbike, 2026-10-30 (pending)
```

## 2. What did I promise Milhouse?

```text
Whacking Day
- Frank Grimes -> Milhouse Van Houten: pass Edna's build as soon as it is available, no date
- Frank Grimes -> Milhouse Van Houten: set up a playtest session with outside people, no date
```

## 3. What commitments do I have with Edna, in both directions, and when are they due?

```text
Whacking Day
- Frank Grimes -> Edna Krabappel: send the list of pending gameplay items of the demo, 2026-09-16 (overdue)
- Edna Krabappel -> Frank Grimes: put together a test build with the four towers, 2026-09-18 (overdue)
- Edna Krabappel -> Frank Grimes: polish the tower controls of the demo, 2026-10-23 (pending)
```

## 4. What commitments do I have with Milhouse, in both directions, and when are they due?

```text
Whacking Day
- Milhouse Van Houten -> Frank Grimes: send a first list of bugs from the test build, 2026-09-21 (overdue)
- Milhouse Van Houten -> Frank Grimes: put together and hand over the test plan of the demo, 2026-09-25 (overdue)
- Milhouse Van Houten -> Frank Grimes: send the QA report of the demo, 2026-10-27 (pending)
- Frank Grimes -> Milhouse Van Houten: pass Edna's build as soon as it is available, no date
- Frank Grimes -> Milhouse Van Houten: set up a playtest session with outside people, no date

Canyonero
- Milhouse Van Houten -> Frank Grimes: send the cleaned-up list of open bugs, 2026-09-16 (overdue)
```

## 5. What commitments are due this week?

```text
Whacking Day
- Selma Bouvier -> Frank Grimes: correct the enemy animations that cut off, 2026-10-13 (pending)
- Frank Grimes -> Lenny Leonard: send the status report for the festival, 2026-10-14 (pending)
- Lenny Leonard -> Frank Grimes: bring in a temporary tester for the demo, 2026-10-15 (pending)
- Edna Krabappel -> Milhouse Van Houten: fix the crashes in the build, 2026-10-16 (pending)

Canyonero
- Marge Simpson -> Frank Grimes: approve the new motorbike sketches, 2026-10-13 (pending)
- Hank Scorpio -> Patty Bouvier: approve the budget of the season ad campaign, 2026-10-13 (pending)
- Patty Bouvier -> Frank Grimes: send the post calendar of the season announcement, 2026-10-16 (pending)
- Milhouse Van Houten -> Lenny Leonard: finish the regression plan of the update, 2026-10-16 (pending)

Itchy & Scratchy Land
- Lenny Leonard -> Frank Grimes: review the budget estimate and send back comments, 2026-10-13 (pending)
- Hank Scorpio -> Lenny Leonard: define the budget ceiling of the prototype, 2026-10-16 (pending)

El Barto
- Edna Krabappel -> Professor Frink: expose the movement events so they can be synced, 2026-10-13 (pending)
- Seymour Skinner -> Hank Scorpio: send the cost of a freelance network programmer, 2026-10-14 (pending)
- Professor Frink -> Seymour Skinner: put together the reconnection proposal with a grace period, 2026-10-15 (pending)
- Hank Scorpio -> Seymour Skinner: decide whether to hire a freelance network programmer, 2026-10-16 (pending)

No project
- Frank Grimes -> Manjula Nahasapeemapetilon: put together the list of which builds QA needs each week, 2026-10-12 (pending)
```
